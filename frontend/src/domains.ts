/** 标签页的显示信息；哪些标签页可用、各有多少篇，由 public/data/index.json 决定 */
export const DOMAIN_META: Record<string, { label: string; subtitle: string; description: string }> = {
  transcriptomics: {
    label: 'Transcriptomics',
    subtitle: 'LLM-annotated spatial transcriptomics literature',
    description:
      'Sequencing- and imaging-based spatial transcriptomics: technologies, computational methods, atlases and applications.',
  },
  proteomics: {
    label: 'Proteomics',
    subtitle: 'LLM-annotated spatial proteomics literature: multiplexed imaging, IMC/MIBI, mass spectrometry imaging',
    description:
      'Highly multiplexed tissue imaging (IMC, MIBI, CODEX, CyCIF, …), multiplex IF/IHC and protein mass spectrometry imaging.',
  },
  multiomics: {
    label: 'Multi-omics & Other',
    subtitle: 'LLM-annotated spatial multi-omics, epigenomics and metabolomics literature',
    description:
      'Spatial multi-omics that measure several molecular layers, plus spatial epigenomics, metabolomics, lipidomics and glycomics.',
  },
};

export const OVERVIEW = 'overview';
