exports.shorthands = undefined;

/** @param {import('node-pg-migrate').MigrationBuilder} pgm */
exports.up = (pgm) => {
  pgm.sql(`
    CREATE TABLE cache_externo (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      fonte VARCHAR(30) NOT NULL,
      chave_consulta TEXT NOT NULL,
      resposta JSONB NOT NULL,
      criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
      expira_em TIMESTAMPTZ NOT NULL,
      UNIQUE (fonte, chave_consulta)
    );
  `);

  pgm.sql('CREATE INDEX ON cache_externo (fonte, chave_consulta, expira_em);');
};

/** @param {import('node-pg-migrate').MigrationBuilder} pgm */
exports.down = (pgm) => {
  pgm.sql('DROP TABLE IF EXISTS cache_externo;');
};
