exports.shorthands = undefined;

/**
 * Denúncias estruturadas: vetor de distribuição, ciclo de revisão e uma denúncia por
 * (link, sessão anônima). Ver docs/denuncias-responsabilidade.md.
 * @param {import('node-pg-migrate').MigrationBuilder} pgm
 */
exports.up = (pgm) => {
  pgm.sql(`
    ALTER TABLE denuncias
      ADD COLUMN vetor VARCHAR(30),
      ADD COLUMN status VARCHAR(20) NOT NULL DEFAULT 'pendente',
      ADD COLUMN revisado_em TIMESTAMPTZ,
      ADD COLUMN revisado_por UUID REFERENCES usuarios(id) ON DELETE SET NULL;
  `);
  pgm.sql('CREATE UNIQUE INDEX denuncias_link_sessao_uniq ON denuncias (link_id, sessao_anonima);');
  pgm.sql('CREATE INDEX denuncias_status_idx ON denuncias (status);');
};

/**
 * @param {import('node-pg-migrate').MigrationBuilder} pgm
 */
exports.down = (pgm) => {
  pgm.sql('DROP INDEX IF EXISTS denuncias_status_idx;');
  pgm.sql('DROP INDEX IF EXISTS denuncias_link_sessao_uniq;');
  pgm.sql(`
    ALTER TABLE denuncias
      DROP COLUMN IF EXISTS revisado_por,
      DROP COLUMN IF EXISTS revisado_em,
      DROP COLUMN IF EXISTS status,
      DROP COLUMN IF EXISTS vetor;
  `);
};
