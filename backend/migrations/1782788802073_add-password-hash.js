exports.shorthands = undefined;

/** @param {import('node-pg-migrate').MigrationBuilder} pgm */
exports.up = (pgm) => {
  pgm.sql(`ALTER TABLE usuarios ADD COLUMN password_hash VARCHAR(255);`);
  pgm.sql(`ALTER TABLE usuarios ADD COLUMN nome VARCHAR(100);`);
};

/** @param {import('node-pg-migrate').MigrationBuilder} pgm */
exports.down = (pgm) => {
  pgm.sql(`ALTER TABLE usuarios DROP COLUMN IF EXISTS password_hash;`);
  pgm.sql(`ALTER TABLE usuarios DROP COLUMN IF EXISTS nome;`);
};
