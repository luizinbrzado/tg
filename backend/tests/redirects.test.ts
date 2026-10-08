import { followRedirects, HttpRequester, tlsCertErrorCode } from '../src/services/redirects';

function makeRequester(responses: Record<string, { statusCode: number; location?: string; body?: string }>): HttpRequester {
  return async (url: string) => {
    const res = responses[url];
    if (!res) throw new Error(`URL nao mapeada no mock: ${url}`);
    return {
      statusCode: res.statusCode,
      headers: res.location ? { location: res.location } : {},
      body: res.body ?? '',
    };
  };
}

describe('followRedirects', () => {
  it('retorna um unico hop quando a URL nao redireciona', async () => {
    const req = makeRequester({ 'https://exemplo.com': { statusCode: 200 } });
    const hops = await followRedirects('https://exemplo.com', req);

    expect(hops).toHaveLength(1);
    expect(hops[0].sequencia).toBe(0);
    expect(hops[0].url).toBe('https://exemplo.com');
    expect(hops[0].statusHttp).toBe(200);
    expect(hops[0].dominio).toBe('exemplo.com');
  });

  it('segue cadeia de redirecionamentos 301 ate o destino', async () => {
    const req = makeRequester({
      'https://curto.io/abc': { statusCode: 301, location: 'https://destino.com/pagina' },
      'https://destino.com/pagina': { statusCode: 200 },
    });
    const hops = await followRedirects('https://curto.io/abc', req);

    expect(hops).toHaveLength(2);
    expect(hops[0].statusHttp).toBe(301);
    expect(hops[1].url).toBe('https://destino.com/pagina');
    expect(hops[1].statusHttp).toBe(200);
  });

  it('para ao detectar loop (mesmo url+dominio repetido)', async () => {
    const req = makeRequester({
      'https://loop.com/a': { statusCode: 302, location: 'https://loop.com/b' },
      'https://loop.com/b': { statusCode: 302, location: 'https://loop.com/a' },
    });
    const hops = await followRedirects('https://loop.com/a', req);

    // a: visto, b: visto, tenta voltar para a: hash ja existe → para
    expect(hops).toHaveLength(2);
    expect(hops.map((h) => h.url)).toEqual(['https://loop.com/a', 'https://loop.com/b']);
  });

  it('para no limite de 15 hops mesmo sem loop', async () => {
    const responses: Record<string, { statusCode: number; location?: string }> = {};
    for (let i = 0; i < 20; i++) {
      responses[`https://hop.com/${i}`] = {
        statusCode: 302,
        location: `https://hop.com/${i + 1}`,
      };
    }
    responses['https://hop.com/20'] = { statusCode: 200 };

    const req = makeRequester(responses);
    const hops = await followRedirects('https://hop.com/0', req);

    expect(hops).toHaveLength(15);
  });

  it('segue a cadeia mesmo com certificado invalido e marca o hop como tlsInvalido', async () => {
    const req: HttpRequester = async (url) => {
      if (url === 'https://curto.io/x') return { statusCode: 301, headers: { location: 'https://phishing.test/login' }, body: '' };
      return { statusCode: 200, headers: {}, body: '', tlsInvalido: true, tlsErro: 'UNABLE_TO_VERIFY_LEAF_SIGNATURE' };
    };
    const hops = await followRedirects('https://curto.io/x', req);
    expect(hops).toHaveLength(2);
    expect(hops[0].tlsInvalido).toBeUndefined();
    expect(hops[1].tlsInvalido).toBe(true);
    expect(hops[1].tlsErro).toBe('UNABLE_TO_VERIFY_LEAF_SIGNATURE');
  });

  it('classifica apenas erros de certificado como candidatos a nova tentativa sem validacao', () => {
    expect(tlsCertErrorCode({ code: 'UNABLE_TO_VERIFY_LEAF_SIGNATURE' })).toBe('UNABLE_TO_VERIFY_LEAF_SIGNATURE');
    expect(tlsCertErrorCode({ code: 'CERT_HAS_EXPIRED' })).toBe('CERT_HAS_EXPIRED');
    expect(tlsCertErrorCode({ code: 'ECONNREFUSED' })).toBeNull();
    expect(tlsCertErrorCode({ code: 'ENOTFOUND' })).toBeNull();
    expect(tlsCertErrorCode(new Error('timeout'))).toBeNull();
    expect(tlsCertErrorCode(null)).toBeNull();
  });

  it('decodifica &amp; no meta-refresh (URL com query)', async () => {
    const req = makeRequester({
      'https://a.com': {
        statusCode: 200,
        body: '<meta http-equiv="refresh" content="0; url=https://b.com/p?x=1&amp;y=2">',
      },
      'https://b.com/p?x=1&y=2': { statusCode: 200 },
    });
    const hops = await followRedirects('https://a.com', req);
    expect(hops.map((h) => h.url)).toEqual(['https://a.com', 'https://b.com/p?x=1&y=2']);
  });

  it('meta-refresh para a propria pagina (com &amp;) encerra como loop, sem inflar a cadeia', async () => {
    // caso real: api.whatsapp.com/send repete o meta-refresh para si mesma
    const self = 'https://wa.test/send/?phone=1&text&type=phone_number';
    const req = makeRequester({
      [self]: {
        statusCode: 200,
        body: '<meta http-equiv="refresh" content="0; url=https://wa.test/send/?phone=1&amp;text&amp;type=phone_number">',
      },
    });
    const hops = await followRedirects(self, req);
    expect(hops).toHaveLength(1);
  });

  it('segue meta-refresh quando o status e 200', async () => {
    const req = makeRequester({
      'https://antigo.com': {
        statusCode: 200,
        body: '<html><head><meta http-equiv="refresh" content="0; url=https://novo.com"></head></html>',
      },
      'https://novo.com/': { statusCode: 200 }, // new URL() normaliza para trailing slash
    });
    const hops = await followRedirects('https://antigo.com', req);

    expect(hops).toHaveLength(2);
    expect(hops[1].url).toBe('https://novo.com/');
  });

  it('resolve Location relativa contra a URL atual', async () => {
    const req = makeRequester({
      'https://site.com/caminho': { statusCode: 302, location: '/novo-caminho' },
      'https://site.com/novo-caminho': { statusCode: 200 },
    });
    const hops = await followRedirects('https://site.com/caminho', req);

    expect(hops).toHaveLength(2);
    expect(hops[1].url).toBe('https://site.com/novo-caminho');
  });
});
