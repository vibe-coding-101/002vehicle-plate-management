const fs = require('fs');
const path = require('path');
const dotenv = require('dotenv');

function getEnvPaths() {
  return [
    path.resolve(process.cwd(), '.env'),
    path.resolve(__dirname, '../../../.env'),
  ];
}

function loadEnv() {
  for (const envPath of getEnvPaths()) {
    if (!fs.existsSync(envPath)) continue;

    dotenv.config({ path: envPath });
    if (process.env.JWT_SECRET) {
      return envPath;
    }
  }

  return null;
}

module.exports = { getEnvPaths, loadEnv };
