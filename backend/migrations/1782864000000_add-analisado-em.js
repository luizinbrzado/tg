exports.shorthands = undefined;

/**
 * @param {import('node-pg-migrate').MigrationBuilder} pgm
 */
exports.up = (pgm) => {
  pgm.sql('ALTER TABLE links ADD COLUMN analisado_em TIMESTAMPTZ;');
  pgm.sql("CREATE INDEX ON links (analisado_em) WHERE status = 'analisado';");
};

/**
 * @param {import('node-pg-migrate').MigrationBuilder} pgm
 */
exports.down = (pgm) => {
  pgm.sql('ALTER TABLE links DROP COLUMN IF EXISTS analisado_em;');
};
