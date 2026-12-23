"""
Shared Asset Vault Manager for finance-infographic-replica.
Maintains a reusable local (or standalone Git) library of host rigs, cutout 3D props,
atmosphere B-rolls, BGMs, and SFX so Agents check & reuse existing assets BEFORE generating new ones.

Usage:
  python asset_vault.py init --vault "./finance-asset-vault"
  python asset_vault.py search --vault "./finance-asset-vault" --keywords "汽车,工厂,芯片,钞票"
  python asset_vault.py add --vault "./finance-asset-vault" --category props --file "./prop_chip.png" --tags "芯片,半导体,科技"
  python asset_vault.py export --vault "./finance-asset-vault" --category props --names "prop_car.png,prop_factory.png" --to "./remotion-app/public/assets/props"
  python asset_vault.py list --vault "./finance-asset-vault"
"""

import argparse
import json
import shutil
from datetime import datetime
from pathlib import Path

CATEGORIES = ("host", "props", "broll", "bgm", "sfx")
CAT_SUBDIRS = {
    "host": "host",
    "props": "props",
    "broll": "broll",
    "bgm": "audio/bgm",
    "sfx": "audio/sfx",
}


def load_manifest(vault: Path) -> dict:
    mpath = vault / "manifest.json"
    if not mpath.exists():
        return {"version": 1, "updated_at": "", "assets": []}
    return json.loads(mpath.read_text(encoding="utf-8"))


def save_manifest(vault: Path, data: dict):
    data["updated_at"] = datetime.now().isoformat(timespec="seconds")
    (vault / "manifest.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def cmd_init(args):
    vault = Path(args.vault).resolve()
    for sub in CAT_SUBDIRS.values():
        (vault / sub).mkdir(parents=True, exist_ok=True)
    mpath = vault / "manifest.json"
    if not mpath.exists():
        save_manifest(vault, {"version": 1, "updated_at": "", "assets": []})
    readme = vault / "README.md"
    if not readme.exists():
        readme.write_text(
            "# Finance Infographic Shared Asset Vault\n\n"
            "跨期可复用的财经信息图视频资产库（可单独 `git init` 托管为独立素材仓库）。\n"
            "每次制作新视频前，Agent 优先检索 `manifest.json` 复用已有素材，仅补生缺口素材并回写入库。\n",
            encoding="utf-8",
        )
    print(f"[OK] Initialized asset vault at: {vault}")


def cmd_add(args):
    vault = Path(args.vault).resolve()
    src = Path(args.file).resolve()
    if not src.exists():
        raise FileNotFoundError(f"Source file not found: {src}")

    sub = CAT_SUBDIRS[args.category]
    if args.subdir:
        dst_dir = vault / sub / args.subdir
    else:
        dst_dir = vault / sub
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / (args.name or src.name)
    if src != dst:
        shutil.copy2(src, dst)

    rel_path = dst.relative_to(vault).as_posix()
    tags = [t.strip() for t in (args.tags or "").replace("，", ",").split(",") if t.strip()]

    data = load_manifest(vault)
    assets = [a for a in data["assets"] if a.get("path") != rel_path]
    entry = {
        "name": dst.name,
        "category": args.category,
        "path": rel_path,
        "tags": tags,
        "notes": args.notes or "",
    }
    assets.append(entry)
    assets.sort(key=lambda x: (x["category"], x["path"]))
    data["assets"] = assets
    save_manifest(vault, data)
    print(f"[ADDED] {rel_path} | tags={tags}")


def cmd_search(args):
    vault = Path(args.vault).resolve()
    data = load_manifest(vault)
    keywords = [k.strip() for k in args.keywords.replace("，", ",").split(",") if k.strip()]

    hits = {}
    missing = []
    for kw in keywords:
        kw_low = kw.lower()
        matched = []
        for item in data["assets"]:
            if args.category and item["category"] != args.category:
                continue
            hay = " ".join([item["name"], item["path"], item.get("notes", ""), *item.get("tags", [])]).lower()
            if kw_low in hay:
                matched.append(item)
        if matched:
            hits[kw] = matched
        else:
            missing.append(kw)

    print("=== ASSET VAULT SEARCH RESULT ===")
    for kw, items in hits.items():
        paths = ", ".join(f"{it['name']} ({it['path']})" for it in items)
        print(f"  [REUSE]   '{kw}' -> {paths}")
    for kw in missing:
        print(f"  [MISSING] '{kw}' -> 需要本轮补生并回写入库")
    print(f"\nSummary: {len(hits)} reusable / {len(missing)} missing (out of {len(keywords)} requested)")


def cmd_export(args):
    vault = Path(args.vault).resolve()
    out_dir = Path(args.to).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    data = load_manifest(vault)

    names = [n.strip() for n in args.names.replace("，", ",").split(",") if n.strip()] if args.names else []
    count = 0
    for item in data["assets"]:
        if args.category and item["category"] != args.category:
            continue
        if names and item["name"] not in names and item["path"] not in names:
            continue
        src = vault / item["path"]
        if not src.exists():
            print(f"[WARN] Missing on disk: {src}")
            continue
        # Preserve nested subfolder for host assets (e.g. mouths/)
        if args.preserve_subpath and args.category:
            rel_inside = Path(item["path"]).relative_to(CAT_SUBDIRS[args.category])
            dst = out_dir / rel_inside
        else:
            dst = out_dir / src.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        count += 1
    print(f"[OK] Exported {count} asset(s) -> {out_dir}")


def cmd_list(args):
    vault = Path(args.vault).resolve()
    data = load_manifest(vault)
    by_cat = {}
    for it in data["assets"]:
        by_cat.setdefault(it["category"], []).append(it)
    for cat in CATEGORIES:
        items = by_cat.get(cat, [])
        if not items:
            continue
        print(f"\n[{cat}] ({len(items)})")
        for it in items:
            print(f"  - {it['path']:45s} | {', '.join(it.get('tags', []))}")


def main():
    p = argparse.ArgumentParser(description="Shared Asset Vault Manager")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("--vault", required=True)
    p_init.set_defaults(func=cmd_init)

    p_add = sub.add_parser("add")
    p_add.add_argument("--vault", required=True)
    p_add.add_argument("--category", choices=CATEGORIES, required=True)
    p_add.add_argument("--file", required=True)
    p_add.add_argument("--tags", default="")
    p_add.add_argument("--subdir", default="")
    p_add.add_argument("--name", default="")
    p_add.add_argument("--notes", default="")
    p_add.set_defaults(func=cmd_add)

    p_search = sub.add_parser("search")
    p_search.add_argument("--vault", required=True)
    p_search.add_argument("--keywords", required=True)
    p_search.add_argument("--category", choices=CATEGORIES, default=None)
    p_search.set_defaults(func=cmd_search)

    p_exp = sub.add_parser("export")
    p_exp.add_argument("--vault", required=True)
    p_exp.add_argument("--to", required=True)
    p_exp.add_argument("--category", choices=CATEGORIES, default=None)
    p_exp.add_argument("--names", default="")
    p_exp.add_argument("--preserve-subpath", action="store_true")
    p_exp.set_defaults(func=cmd_export)

    p_ls = sub.add_parser("list")
    p_ls.add_argument("--vault", required=True)
    p_ls.set_defaults(func=cmd_list)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
