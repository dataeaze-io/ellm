import Ajv from "ajv";
import configData from "./config.json";
import configSchema from "./configSchema.json";

const ENV = process.env.REACT_APP_ENV || "development";
const ajv = new Ajv();
const validate = ajv.compile(configSchema);
const isValid = validate(configData);

if (!isValid) {
  console.error("Invalid config:", validate.errors);
  throw new Error("Configuration validation failed. Check config.json.");
}

const config = configData[ENV];

export default config;
