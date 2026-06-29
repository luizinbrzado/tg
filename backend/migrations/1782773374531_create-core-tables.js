exports.shorthands = undefined;

/**
 * @param {import('node-pg-migrate').MigrationBuilder} pgm
 */
exports.up = (pgm) => {
  pgm.sql('CREATE EXTENSION IF NOT EXISTS pgcrypto;');

  pgm.sql(`
    CREATE TABLE usuarios (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      email VARCHAR(255) NOT NULL UNIQUE,
      papel VARCHAR(20) NOT NULL DEFAULT 'usuario',
      criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
    );
  `);

  pgm.sql(`
    CREATE TABLE links (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      usuario_id UUID REFERENCES usuarios(id) ON DELETE SET NULL,
      slug VARCHAR(16) NOT NULL UNIQUE,
      url_original TEXT NOT NULL,
      status VARCHAR(20) NOT NULL DEFAULT 'pendente',
      score_final SMALLINT CHECK (score_final BETWEEN 0 AND 100),
      composicao_score JSONB,
      criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
    );
  `);

  pgm.sql(`
    CREATE TABLE hops (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      link_id UUID NOT NULL REFERENCES links(id) ON DELETE CASCADE,
      sequencia SMALLINT NOT NULL,
      url TEXT NOT NULL,
      dominio VARCHAR(255) NOT NULL,
      status_http SMALLINT,
      score_parcial SMALLINT CHECK (score_parcial BETWEEN 0 AND 100),
      analise JSONB,
      criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
      UNIQUE (link_id, sequencia)
    );
  `);

  pgm.sql(`
    CREATE TABLE analises (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      link_id UUID NOT NULL REFERENCES links(id) ON DELETE CASCADE,
      tipo VARCHAR(20) NOT NULL,
      iniciado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
      finalizado_em TIMESTAMPTZ,
      duracao_ms INTEGER
    );
  `);

  pgm.sql(`
    CREATE TABLE alertas (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      link_id UUID NOT NULL REFERENCES links(id) ON DELETE CASCADE,
      usuario_id UUID REFERENCES usuarios(id) ON DELETE SET NULL,
      tipo VARCHAR(30) NOT NULL,
      mensagem TEXT NOT NULL,
      criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
    );
  `);

  pgm.sql(`
    CREATE TABLE denuncias (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      link_id UUID NOT NULL REFERENCES links(id) ON DELETE CASCADE,
      sessao_anonima VARCHAR(64) NOT NULL,
      motivo VARCHAR(50) NOT NULL,
      descricao TEXT,
      criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
    );
  `);

  pgm.sql('CREATE INDEX ON hops (link_id);');
  pgm.sql('CREATE INDEX ON analises (link_id);');
  pgm.sql('CREATE INDEX ON alertas (link_id);');
  pgm.sql('CREATE INDEX ON alertas (usuario_id);');
  pgm.sql('CREATE INDEX ON denuncias (link_id);');
};

/**
 * @param {import('node-pg-migrate').MigrationBuilder} pgm
 */
exports.down = (pgm) => {
  pgm.sql('DROP TABLE IF EXISTS denuncias;');
  pgm.sql('DROP TABLE IF EXISTS alertas;');
  pgm.sql('DROP TABLE IF EXISTS analises;');
  pgm.sql('DROP TABLE IF EXISTS hops;');
  pgm.sql('DROP TABLE IF EXISTS links;');
  pgm.sql('DROP TABLE IF EXISTS usuarios;');
};
