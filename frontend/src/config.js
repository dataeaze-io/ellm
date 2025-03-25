import configData from './config.json';

const ENV = process.env.REACT_APP_ENV || "development";

const config = configData[ENV];

export default config;
