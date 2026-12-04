// Medições da Fase 0 do W1, feitas em 2026-12-04 com OficinaOS main 6136924,
// imagem ghcr.io/braindeadpt/oficinaos:latest + postgres:16-alpine e seed demo.
// Os requisitos publicados incluem margem: mínimo = pico medido × 2, arredondado;
// recomendado = o dobro do mínimo, sem descer abaixo de valores práticos de sistema operativo.
export const requirements = {
  measuredAt: "2026-12-04",
  appVersion: "main 6136924",
  docker: {
    imageAppBytes: 1_690_000_000,
    imagePostgresBytes: 420_000_000,
    initialPostgresVolumeBytes: 70_710_000,
    finalPostgresVolumeBytes: 70_870_000,
    finalDatabaseBytes: 13_401_111,
    initialUploadsBytes: 8_340,
    finalUploadsBytes: 4_592_736,
    idle: {
      average: { appRamMiB: 179.7, dbRamMiB: 37.9, appCpuPercent: 0.69, dbCpuPercent: 1.11 },
      peak: { appRamMiB: 191.2, dbRamMiB: 56.7, appCpuPercent: 7.86, dbCpuPercent: 13.03 },
    },
    load: {
      average: { appRamMiB: 192.6, dbRamMiB: 40.6, appCpuPercent: 0.93, dbCpuPercent: 0.77 },
      peak: { appRamMiB: 222.8, dbRamMiB: 66, appCpuPercent: 7.11, dbCpuPercent: 5.01 },
    },
  },
  growth: {
    repairsPerDay: 10,
    photosPerRepair: 2,
    averageRepairBytes: 7_782,
    averagePhotoBytes: 114_660,
    oneYearBytes: 866_000_000,
  },
  notes: "Carga medida: abrir a app, listar reparações, criar 20 fichas, pesquisar e enviar 40 fotos JPEG (~115 KB cada). Crescimento de 1 ano: 3650 reparações × 7,8 KB + 7300 fotos × 114,7 KB ≈ 866 MB.",
  published: {
    computer: { cpu: "64 bits, 2 núcleos", ramGb: 4, diskGb: 20, system: "Windows 11 ou Linux com Docker" },
    recommendedComputer: { cpu: "64 bits, 4 núcleos", ramGb: 8, diskGb: 40, system: "Windows 11 ou Linux com Docker" },
    nas: { arch: "64 bits", docker: true, ramGb: 2 },
    vps: {
      minimum: { vcpu: "1–2", ramGb: 2, diskGb: 20 },
      recommended: { vcpu: 2, ramGb: 4, diskGb: 40 },
    },
  },
} as const;
