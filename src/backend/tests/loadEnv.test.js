const path = require('path');

describe('loadEnv', () => {
  const rootEnvPath = path.resolve(__dirname, '../../../.env');
  const backendDir = path.resolve(__dirname, '..');

  afterEach(() => {
    jest.resetModules();
    delete process.env.JWT_SECRET;
    process.chdir(backendDir);
  });

  test('在 backend 目录启动时，仍会回退读取项目根目录 .env', () => {
    process.chdir(backendDir);
    delete process.env.JWT_SECRET;

    const { loadEnv } = require('../config/loadEnv');
    loadEnv();

    expect(process.env.JWT_SECRET).toBeDefined();
    expect(process.env.JWT_SECRET).not.toBe('');
    expect(process.env.JWT_SECRET).toBe(
      require('dotenv').parse(require('fs').readFileSync(rootEnvPath)).JWT_SECRET
    );
  });
});
