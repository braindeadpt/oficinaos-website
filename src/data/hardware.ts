// Preços indicativos de hardware e alojamento, confirmados em lojas portuguesas e páginas
// oficiais em 2026-12. Não são links de afiliados nem recomendações de lojas concretas.
// Valores de hardware em euros com IVA, salvo indicação em contrário no texto da página.
export const hardware = {
  updatedAt: "2026-12",
  reused: { cost: 0 },
  refurbishedMiniPc8th: { min: 175, max: 195, example: "mini-PC de escritório recondicionado, i5 de 8.ª geração, 8 GB, SSD 256 GB" },
  refurbishedMiniPcOlder: { min: 120, max: 150, example: "mini-PC recondicionado i5 de 6.ª/7.ª geração, 8 GB, SSD" },
  newMiniPcN100: { min: 230, max: 380, example: "mini-PC novo Intel N100, 16 GB, SSD 500 GB" },
  nas2bay: { min: 240, max: 420, note: "sem discos" },
  nasDisk2tb: { min: 96, max: 180, each: true },
  nasDisk4tb: { min: 222, max: 231, each: true },
  ups: { min: 70, max: 90 },
  externalBackupDisk: { min: 85, max: 125 },
  replacementSsd: { min: 60, max: 75 },
  vpsEu: { monthlyMin: 4, monthlyMax: 8, backupPercent: 20 },
  energy: {
    desktopPcWatts: [30, 60],
    desktopPcMonthly: [5, 9],
    miniPcWatts: [10, 15],
    miniPcMonthly: [2, 3],
    nasWatts: [15, 25],
    nasMonthly: [3, 5],
  },
} as const;
