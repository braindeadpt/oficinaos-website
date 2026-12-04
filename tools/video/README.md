# Vídeo demo — pipeline de captura e montagem

Gera `public/video/oficinaos-demo.mp4` (1920×864, ~60 s) a partir de frames
estáticos da app + cards de título, com montagem Ken Burns (`zoompan`) e
transições `xfade`. O vídeo atual foi capturado com a app na marca
«Azul Safira + Menta» — **regravar sempre que a UI da app mudar de forma
visível** (ver checklist de rebrand em `reparilo/docs/ecosystem.md`).

## Peças

| Ficheiro | Papel |
|---|---|
| `capture.py` | Playwright: login demo → `f1-dashboard`, `f2-checkin`, `f3-quote` |
| `build.py` | ffmpeg: storyboard → zoompan + xfade → mp4 (h264 crf 18, faststart, AAC silencioso) |
| `card.html` / `phone.html` | Templates dos cards PT-PT (título, passos, RGPD, fim) e dos frames de telemóvel (tracking pendente/aprovado) — renderizar uma vez por rebrand, reutilizar enquanto a marca não mudar |
| `ROTEIRO.md` | Narrativa e estrutura de cenas |

Os cards (`c1..c6`) e frames de telemóvel (`phone-pending`, `phone-approved`)
estão **versionados em `tools/video/assets/`** — são artefactos de marca,
só mudam num rebrand. Para montar, copia-os para a pasta de trabalho junto
com os frames capturados. Num rebrand futuro, regeneram-se dos templates
(`card.html`, `phone.html`) e substituem-se aqui.

## Regenerar os assets de marca num rebrand

Os 8 PNG de `assets/` só se refazem quando a marca muda. Procedimento exato:

1. **Viewport de render: 1920×863** — as dimensões exatas do `body` dos dois
   templates. Qualquer browser headless serve (Playwright, WebBridge, etc.);
   a precisão de 1 px não é crítica porque o `zoompan` escala/corta.
2. **Cards `c1..c6`** — `card.html` lê a query string:

   | parâmetro | papel |
   |---|---|
   | `logo` | wordmark — o sufixo `OS` fica branco, o resto azul (ex.: `OficinaOS`) |
   | `t` | título; `*trecho*` entre asteriscos fica a azul-accent |
   | `s` | subtítulo (opcional) |
   | `b` | badge/pílula (opcional) |
   | `step` | etiqueta pequena em caps (ex.: `PASSO 1`) |

   Os textos de cada card são os da tabela de cenas do `ROTEIRO.md`:
   c1 ← cena 1 (título), c2 ← cena 3 (passo 1), c3 ← cena 5 (passo 2),
   c4 ← cena 7 (passo 3), c5 ← cena 10 (RGPD), c6 ← cena 11 (final).
   Exemplo: `card.html?logo=OficinaOS&step=PASSO%201&t=*Check-in*%20em%20segundos`
3. **Frames de telemóvel** — `phone.html` lê `?img=` (default `f5-crop.png`):
   - captura a página pública de tracking (depois da verificação
     jobCode + últimos 4 dígitos) **antes** e **depois** de «Aprovar orçamento»;
   - o crop da coluna central (~620 px) dessas capturas é o `f5-crop` de cada
     estado — ver ROTEIRO secção 3; o `object-fit: contain` do template trata
     do enquadramento dentro do bezel;
   - renderiza um PNG por estado: `phone-pending.png` e `phone-approved.png`.
4. **Nomes e sítio** — grava como `c1-title.png`, `c2-step1.png`, `c3-step2.png`,
   `c4-step3.png`, `c5-rgpd.png`, `c6-end.png`, `phone-pending.png`,
   `phone-approved.png` em `tools/video/assets/` e commita: os PNG são
   versionados de propósito — um checkout limpo tem de conseguir montar o
   vídeo sem regenerar nada.

## Como regravar (posto completo, ~30 min)

1. **Base de dados demo** (repo `reparilo`): o seed só corre se o nome da DB
   contiver «demo» delimitado (regex `/(^|_)demo(_|$)/i` — `reparilo_demo`
   serve) e com ambiente sem segredos reais. Com Docker:
   ```bash
   docker compose up -d db                      # postgres interno
   docker compose exec db psql -U reparilo -d reparilo -c "CREATE DATABASE reparilo_demo"
   # correr migrate + seed com env sanitizado (sem chaves externas — a app
   # recusa DEMO_MODE com segredos presentes) e DATABASE_URL a apontar para
   # a reparilo_demo; ver exemplo em /tmp/env-demo na última gravação
   bun run prisma migrate deploy
   bun run prisma/seed-demo.ts                  # cria user demo + 60 jobs
   ```
2. **Servir a app SEM demo mode** (senão aparece a faixa azul «Demo» no
   vídeo): backend normal (`bun run server/index.ts`) com a mesma DB;
   garantir que `EXTRA_TRUSTED_ORIGINS` inclui a origem usada. O login de
   captura é `demo` / `demo-mode-oficinaos-2026`.
3. **Capturar** — no repo `oficinaos-website` (o backend é do `reparilo`, mas o script é deste): `python "C:/Users/<tu>/Documents/oficinaos-website/tools/video/capture.py" http://localhost:4001 "<pasta-trabalho>"`
4. **Montar**: copia `tools/video/assets/*.png` para a pasta de trabalho e, **dentro
   dela**, invoca o script pelo caminho absoluto do repo — os inputs são lidos do
   diretório corrente, não da pasta do script:
   `python "C:/Users/<tu>/Documents/oficinaos-website/tools/video/build.py"`
   (precisa dos 8 PNG + os 3 frames capturados na pasta; ffmpeg no PATH)
5. **Posters**: frame representativo (t=6, painel) em 640/1280 → webp + avif
   ```bash
   for w in 640 1280; do
     ffmpeg -y -ss 6 -i oficinaos-demo.mp4 -frames:v 1 -vf scale=$w:-2 p.png &&
     ffmpeg -y -i p.png -c:v libwebp -quality 82 oficinaos-demo-poster-$w.webp &&
     ffmpeg -y -i p.png -c:v libaom-av1 -crf 34 oficinaos-demo-poster-$w.avif ||
     { echo "poster $w falhou — parar aqui e NÃO copiar outputs"; break; }
   done
   ```
6. Copiar mp4 + posters para `public/video/`, abrir PR. O `<video>` na
   landing referencia estes caminhos — não mudar nomes.

## Notas duras de ouvido

- O backend exige `Origin` confiável no login — incluir a porta certa em
  `EXTRA_TRUSTED_ORIGINS` ou o POST devolve 403 `INVALID_ORIGIN`.
- Em Windows, `bun --env-file` precisa de path Windows (`C:\...`), não MSYS.
- Se o ffmpeg não conhecer `-filter_complex_script`, usar `-filter_complex`
  inline (o build.py já o faz).
- A lista de jobs pagina por data — navegar diretamente para
  `/jobs/demo-job-004` em vez de procurar na lista.
