import { Config } from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setOverwriteOutput(true);
Config.setCodec('h264');
// Optional: uncomment and point to your local Chrome to skip downloading chrome-headless-shell
// Config.setBrowserExecutable('C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe');
// Config.setChromeMode('chrome-for-testing');
