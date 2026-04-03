const Database = require('better-sqlite3');
const bcrypt = require('bcryptjs');
const path = require('path');

const DB_PATH = process.env.DB_PATH || path.join(__dirname, 'database.sqlite');

let db = null;

function getDb() {
  if (!db) {
    db = new Database(DB_PATH);
    db.pragma('journal_mode = WAL');
    db.pragma('foreign_keys = ON');
  }
  return db;
}

function initDatabase() {
  const db = getDb();

  // 创建管理员表
  db.exec(`
    CREATE TABLE IF NOT EXISTS admin (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      username TEXT NOT NULL UNIQUE,
      password_hash TEXT NOT NULL,
      force_change_pwd INTEGER NOT NULL DEFAULT 0,
      created_at TEXT NOT NULL DEFAULT (datetime('now')),
      updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
  `);

  // 创建车牌表
  db.exec(`
    CREATE TABLE IF NOT EXISTS plate (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      plate_number TEXT NOT NULL UNIQUE,
      owner_name TEXT NOT NULL,
      phone TEXT,
      vehicle_type TEXT NOT NULL CHECK(vehicle_type IN ('monthly', 'temporary')),
      monthly_start TEXT,
      monthly_end TEXT,
      remark TEXT,
      created_at TEXT NOT NULL DEFAULT (datetime('now')),
      updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
  `);

  // 创建进出记录表
  db.exec(`
    CREATE TABLE IF NOT EXISTS record (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      plate_id INTEGER,
      plate_number TEXT NOT NULL,
      vehicle_type TEXT NOT NULL,
      entry_time TEXT NOT NULL,
      exit_time TEXT,
      duration_minutes INTEGER,
      fee REAL DEFAULT 0,
      status TEXT NOT NULL CHECK(status IN ('in', 'out')),
      created_at TEXT NOT NULL DEFAULT (datetime('now')),
      updated_at TEXT NOT NULL DEFAULT (datetime('now')),
      FOREIGN KEY (plate_id) REFERENCES plate(id)
    );
  `);

  // 创建系统设置表
  db.exec(`
    CREATE TABLE IF NOT EXISTS setting (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      key TEXT NOT NULL UNIQUE,
      value TEXT NOT NULL,
      description TEXT,
      updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
  `);

  // 创建索引
  db.exec(`
    CREATE INDEX IF NOT EXISTS idx_plate_owner_name ON plate(owner_name);
    CREATE INDEX IF NOT EXISTS idx_plate_vehicle_type ON plate(vehicle_type);
    CREATE INDEX IF NOT EXISTS idx_record_plate_number ON record(plate_number);
    CREATE INDEX IF NOT EXISTS idx_record_entry_time ON record(entry_time);
    CREATE INDEX IF NOT EXISTS idx_record_status ON record(status);
    CREATE INDEX IF NOT EXISTS idx_record_vehicle_type ON record(vehicle_type);
  `);

  // 初始化默认管理员
  const adminExists = db.prepare('SELECT id FROM admin WHERE username = ?').get('admin');
  if (!adminExists) {
    const defaultPassword = process.env.ADMIN_DEFAULT_PASSWORD || 'admin123';
    const passwordHash = bcrypt.hashSync(defaultPassword, 10);
    db.prepare(
      'INSERT INTO admin (username, password_hash, force_change_pwd) VALUES (?, ?, 0)'
    ).run('admin', passwordHash);
  }

  // 初始化默认设置
  const defaultSettings = [
    { key: 'total_spots', value: '100', description: '车位总数' },
    { key: 'monthly_rate', value: '200', description: '月租收费标准（元/月）' },
    { key: 'temp_first_hour_rate', value: '5', description: '临时首小时费率（元）' },
    { key: 'temp_addon_hour_rate', value: '3', description: '临时后续每小时费率（元）' },
    { key: 'free_duration_minutes', value: '15', description: '免费时长（分钟）' },
  ];

  const upsertSetting = db.prepare(
    `INSERT INTO setting (key, value, description, updated_at) VALUES (?, ?, ?, datetime('now'))
     ON CONFLICT(key) DO NOTHING`
  );

  for (const s of defaultSettings) {
    upsertSetting.run(s.key, s.value, s.description);
  }

  console.log('[DB] Database initialized successfully');
}

module.exports = { getDb, initDatabase };
