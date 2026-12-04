// Fonte única de preços e limites comerciais do site (/pro, /precos, calculadora, páginas de módulos).
// Origem das decisões: reparilo/docs/internal/plano-oferta-comercial.md (§2b, §3, §4) — 2026-11-25.
// Valores do Pro e extras em euros, sem IVA. Os valores de `services` são preços finais
// (prestador isento de IVA, artigo 53.º do CIVA) — nunca lhes acrescentar IVA nem escrever «IVA incluído».
// `null` = ainda não decidido pelo dono → o site mostra «a anunciar»/«em breve».
// Nunca escrever preços diretamente no texto (i18n): ler sempre daqui.

export const pricing = {
  pro: {
    /** Mensalidade por conta (multi-loja), com o modelo de IA incluído. */
    monthlyAiIncluded: 49,
    /** Mensalidade por conta sem IA incluída (chave de IA do próprio cliente, ou sem IA). */
    monthlyByok: 39,
    shopsIncluded: 3,
    extraShopMonthly: 9.9,
    /** Conversas de IA por mês, partilhadas por todas as lojas da conta. */
    conversationsIncluded: 3000,
    trialDays: 14,
    founder: {
      /** Preço de fundador, com IA incluída, fixo durante `months`. */
      monthly: 39,
      months: 12,
      slots: 10,
    },
    annual: {
      /** O cliente escolhe uma das duas ofertas no plano anual. */
      freeMonths: 2,
      setupHoursOffered: 3,
    },
  },
  /** Extras pagos à parte por clientes Pro (modelo «Pro base + extras», 2026-11-25). */
  addons: {
    /** Livro de Ponto por escalão de funcionários. */
    ponto: [
      { upTo: 5, monthly: 9.9 },
      { upTo: 15, monthly: 19.9 },
      { upTo: 30, monthly: 29.9 },
    ],
    balcaoIa: { monthlyAiIncluded: 19, monthlyByok: 9 },
    whatsappOfficial: { activation: 149, monthly: 10 },
    /** Pro base com IA + Livro de Ponto (até 5) + Balcão IA. */
    bundleComplete: { monthly: 69, pontoUpTo: 5 },
  },
  extras: {
    conversationPack: { conversations: 1000, price: 9 },
    whatsappOfficialActivation: 149,
    /** Respostas grátis por mês e por número que a Meta oferece no WhatsApp oficial (desde 1/10/2026). */
    metaFreeServiceMessages: 1000,
  },
  services: {
    hourly: 50,
    /** Faturação em blocos de 15 min, mínimo 30 min, sempre com aviso antes de exceder o previsto. */
    blockMinutes: 15,
    minimumMinutes: 30,
    /** Minutos de dúvidas oferecidos nos primeiros 30 dias, em todos os pacotes. */
    includedQuestionsMinutes: 30,
    includedQuestionsDays: 30,
    dataImportFrom: 50,
    /** Pacotes de instalação/formação por perfil; preço = horas × hourly. */
    installPackages: {
      tecnico: { installHours: 1, trainingHours: 1, trainingOptional: true },
      pequena: { installHours: 2, trainingHours: 2 },
      media: { installHours: 4, trainingHours: 4, trainingSessions: 2 },
      grande: { surveyHours: 2, perShopHours: 2.5, exampleShops: 5, exampleTrainingHours: 6 },
    },
    /** Deslocação presencial a partir do Porto; distância só de ida, por estrada, com volta incluída. */
    onSite: {
      minimumHours: 1,
      base: "Porto",
      zones: [
        { zone: "A", upToKm: 15, price: 25 },
        { zone: "B", upToKm: 40, price: 50 },
        { zone: "C", upToKm: 80, price: 90 },
        { zone: "D", upToKm: 150, price: 150 },
      ],
    },
    /** Alojamento na VPS da OficinaOS: ainda não aberto — lista de espera. */
    hostingMonthly: null,
  },
} as const;

/** Formatação de euros por idioma do site. */
export function euro(locale: "pt" | "en" | "es", value: number, decimals: "auto" | 0 | 2 = "auto"): string {
  const tag = locale === "pt" ? "pt-PT" : locale === "es" ? "es-ES" : "en-IE";
  const isInt = Number.isInteger(value);
  const digits = decimals === "auto" ? (isInt ? 0 : 2) : decimals;
  return new Intl.NumberFormat(tag, {
    style: "currency",
    currency: "EUR",
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value);
}

/** Número com separador de milhares do idioma (ex.: 3.000 / 3,000). */
export function num(locale: "pt" | "en" | "es", value: number): string {
  const tag = locale === "pt" ? "pt-PT" : locale === "es" ? "es-ES" : "en-IE";
  return new Intl.NumberFormat(tag, { useGrouping: "always" } as Intl.NumberFormatOptions).format(value);
}

/** Substitui `{chave}` num texto pelos valores dados. */
export function fill(text: string, vars: Record<string, string | number>): string {
  return text.replace(/\{(\w+)\}/g, (m, k: string) => (k in vars ? String(vars[k]) : m));
}
