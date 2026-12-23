import { staticFile } from 'remotion';

export const COLORS = {
  bgDark: '#0A090B',
  gridLine: 'rgba(255, 255, 255, 0.045)',
  gridLineRed: 'rgba(185, 28, 28, 0.08)',
  crimson: '#C81E24',
  crimsonDeep: '#7F0D14',
  crimsonBright: '#E6393F',
  gold: '#E8B858',
  paperWarm: '#F5EFE2',
  paperWhite: '#F7F5EE',
  inkBlack: '#161312',
  hostBlueBg: 'rgba(8, 22, 42, 0.86)',
  hostBlueAccent: '#45B8FF',
};

export const FONT_FACE_CSS = `
@font-face {
  font-family: 'FinanceSerif';
  src: url('${staticFile('fonts/NotoSerifSC-VF.ttf')}') format('truetype');
  font-weight: 100 900;
  font-style: normal;
}
@font-face {
  font-family: 'FinanceSans';
  src: url('${staticFile('fonts/NotoSansSC-VF.ttf')}') format('truetype');
  font-weight: 100 900;
  font-style: normal;
}
* {
  box-sizing: border-box;
}
`;

export const FONTS = {
  serif: `'FinanceSerif', 'Noto Serif SC', 'STSong', serif`,
  sans: `'FinanceSans', 'Noto Sans SC', 'Microsoft YaHei', sans-serif`,
};
