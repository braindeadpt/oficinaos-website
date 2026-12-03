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
     ffmpeg -ss 6 -i oficinaos-demo.mp4 -frames:v 1 -vf scale=$w:-2 p.png
     ffmpeg -i p.png -c:v libwebp -quality 82 oficinaos-demo-poster-$w.webp
     ffmpeg -i p.png -c:v libaom-av1 -crf 34 oficinaos-demo-poster-$w.avif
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
