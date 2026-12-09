"""Per-domain configuration: PubMed query, label taxonomy and LLM prompt.

Each domain is one tab on the website and one folder under data/.
The three pipeline scripts take `--domain <key>` and read everything from here.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CATEGORIES = ["Research", "Review", "Technology", "Data Resource", "Benchmark", "Protocol"]

BIOLOGICAL_TOPICS = [
    "Cancer", "Neuroscience", "Developmental Biology", "Immunology",
    "Cardiovascular", "Liver & Hepatology", "Kidney & Nephrology",
    "Lung & Respiratory", "Gastrointestinal", "Dermatology",
    "Musculoskeletal", "Plant Biology", "Aging", "Infectious Disease",
    "Metabolism", "Regeneration", "Ophthalmology",
]

# Only for domains whose query deliberately casts a wide net (multiplex IF/IHC, MALDI, ...):
# lets the website hide articles that merely use a technique without spatial-omics content.
RELEVANCE_FIELD = {
    "name": "relevance",
    "kind": "choice",
    "values": ["core", "applied", "peripheral"],
    "prompt": """(string, one of "core", "applied", "peripheral") — how central spatially resolved {omics} profiling is to the article
   - "core" — the article develops, benchmarks or reviews a spatial {omics} technology, computational method or data resource, or spatially resolved multiplexed profiling is its main data
   - "applied" — a biological or clinical study that uses spatial {omics} profiling as a substantial part of its analysis
   - "peripheral" — the technique is used only marginally or without spatial analysis (e.g. a few markers scored per sample, bulk/non-spatial measurements, routine pathology)""",
}

DOMAINS = {
    "transcriptomics": {
        "label": "Transcriptomics",
        "subject": "spatial transcriptomics",
        "query": ('("Spatial Transcriptomics"[MeSH Major Topic]'
                  ' OR "spatial transcriptom*"[Title/Abstract]'
                  ' OR "spatially resolved transcriptom*"[Title/Abstract])'
                  ' AND hasabstract[text] AND english[Language]'),
        "tags": {
            "Spatial Domain Identification": "clustering spots into spatial domains",
            "Spatially Variable Genes": "detecting spatially variable genes",
            "Cell-Type Deconvolution": "estimating cell-type proportions",
            "Cell-Cell Communication": "ligand-receptor / cell interaction",
            "Spatial Trajectory Inference": "pseudotime or trajectory",
            "Spatial Integration": "aligning multiple slices/samples",
            "Multi-Omics Integration": "integrating with proteomics etc.",
            "Niche & Microenvironment": "niche / neighborhood analysis",
            "Gene Imputation": "imputing missing genes / enhancing resolution",
            "Spatial Co-Expression": "co-expression or gene regulatory networks",
            "Image-Based Analysis": "histology image processing / segmentation",
            "3D Reconstruction": "3D reconstruction from 2D slices",
            "Benchmarking & Evaluation": "comparing methods",
            "Spatial Preprocessing": "QC / normalization / pipeline",
            "Spatial Data Simulation": "in silico data simulation",
        },
        "technologies": [
            "Visium", "MERFISH", "Slide-seq", "Stereo-seq", "seqFISH",
            "Xenium", "CosMx", "STARmap", "GeoMx", "DBiT-seq",
            "Pixel-seq", "Curio Seeker", "NAVVIX", "Molecular Cartography",
            "Spatial ATAC-seq", "HDST", "snmC-seq", "Spatial CUT&Tag",
            "LCM / Microdissection",
        ],
        "extra_fields": [],
    },

    "proteomics": {
        "label": "Proteomics",
        "subject": "spatial proteomics",
        "query": ('("spatial proteomic*"[tiab] OR "spatially resolved proteom*"[tiab] OR "spatial proteome"[tiab]'
                  ' OR "imaging mass cytometry"[tiab] OR "multiplexed ion beam imaging"[tiab] OR "MIBI-TOF"[tiab]'
                  ' OR "co-detection by indexing"[tiab] OR PhenoCycler[tiab]'
                  ' OR "cyclic immunofluorescence"[tiab] OR CyCIF[tiab] OR MACSima[tiab]'
                  ' OR "iterative indirect immunofluorescence"[tiab] OR "deep visual proteomics"[tiab]'
                  ' OR "multiplexed tissue imaging"[tiab] OR "highly multiplexed imaging"[tiab]'
                  ' OR "multiplex* immunofluorescence"[tiab] OR "multiplex* immunohistochemistry"[tiab]'
                  ' OR (("MALDI imaging"[tiab] OR "MALDI-MSI"[tiab] OR "mass spectrometry imaging"[tiab])'
                  ' AND (protein*[tiab] OR peptide*[tiab] OR proteom*[tiab])))'
                  ' AND hasabstract[text] AND english[Language]'),
        "tags": {
            "Cell Segmentation": "segmenting cells / nuclei in multiplexed images",
            "Image Preprocessing": "registration, illumination / background / spillover correction, QC",
            "Cell Phenotyping": "assigning cell types or states from marker expression",
            "Spatial Neighborhood & Niche": "cellular neighborhoods, niches, microenvironment composition",
            "Cell-Cell Interaction": "cell contacts, proximity or interaction analysis",
            "Tissue Architecture": "tissue compartments, structures, spatial domains",
            "Spatial Statistics": "spatial point patterns, co-localization, distance metrics",
            "Multi-Modal Integration": "integrating with transcriptomics, H&E or other modalities",
            "3D Reconstruction": "3D imaging or reconstruction from serial sections",
            "Foundation / Deep Learning Model": "deep learning or foundation models on multiplexed images",
            "Biomarker & Prognosis": "spatial biomarkers, survival or prognostic association",
            "Clinical Response Prediction": "predicting therapy response or clinical outcome",
            "Antibody Panel Design & Validation": "designing, validating or optimizing antibody panels",
            "Benchmarking & Evaluation": "comparing methods or platforms",
        },
        "technologies": [
            "IMC / Hyperion", "MIBI", "CODEX / PhenoCycler", "CyCIF", "IBEX", "4i",
            "COMET", "MACSima", "Orion", "GeoMx (Protein)", "CosMx (Protein)",
            "Vectra / Opal mIF", "Multiplex IHC", "Deep Visual Proteomics", "LCM-MS",
            "MALDI-MSI", "Spatial CITE-seq / DBiT (Protein)", "Other Multiplexed Imaging",
        ],
        "extra_fields": [dict(RELEVANCE_FIELD, omics="proteomics")],
    },

    "multiomics": {
        "label": "Multi-omics & Other",
        "subject": "spatial multi-omics and other spatial omics (epigenomics, metabolomics, lipidomics, glycomics)",
        "query": ('("spatial multi-omic*"[tiab] OR "spatial multiomic*"[tiab]'
                  ' OR "spatial multi-modal omic*"[tiab] OR "spatial multimodal omic*"[tiab]'
                  ' OR "spatial CITE-seq"[tiab] OR "Stereo-CITE-seq"[tiab] OR "spatial ATAC-RNA"[tiab]'
                  ' OR "MISAR-seq"[tiab] OR "spatial-Mux-seq"[tiab]'
                  ' OR "spatial metabolom*"[tiab] OR "spatial lipidom*"[tiab] OR "spatial glycom*"[tiab]'
                  ' OR "spatial epigenom*"[tiab] OR "spatial ATAC"[tiab] OR "spatial CUT&Tag"[tiab])'
                  ' AND hasabstract[text] AND english[Language]'),
        "tags": {
            "Multi-Omics Integration": "jointly analysing several molecular layers",
            "Cross-Modal Prediction": "predicting one modality from another (e.g. protein from RNA, omics from H&E)",
            "Spatial Domain Identification": "clustering into spatial domains / tissue regions",
            "Cell-Type Annotation & Deconvolution": "assigning or estimating cell types",
            "Niche & Microenvironment": "niche / neighborhood analysis",
            "Cell-Cell Communication": "ligand-receptor / cell interaction",
            "Gene Regulation & Chromatin": "chromatin accessibility, histone marks, regulatory networks",
            "Metabolic Mapping": "spatial distribution of metabolites / lipids / glycans",
            "Spatial Registration & Alignment": "aligning sections or modalities measured separately",
            "3D Reconstruction": "3D reconstruction from serial sections",
            "Foundation / Deep Learning Model": "deep learning or foundation models across modalities",
            "Benchmarking & Evaluation": "comparing methods or platforms",
            "Preprocessing & QC": "QC / normalization / pipeline",
        },
        "technologies": [
            "Spatial CITE-seq", "DBiT-seq", "Spatial ATAC-seq", "Spatial ATAC-RNA-seq",
            "Spatial CUT&Tag", "MISAR-seq", "Stereo-CITE-seq", "SPOTS", "Visium (with protein)",
            "GeoMx", "CosMx", "Xenium", "IMC / Hyperion", "CODEX / PhenoCycler",
            "MALDI-MSI", "DESI-MSI", "SIMS / NanoSIMS", "Raman / Vibrational Imaging",
        ],
        "extra_fields": [
            dict(RELEVANCE_FIELD, omics="multi-omics"),
            {
                "name": "modalities",
                "kind": "list",
                "values": ["Transcriptome", "Proteome", "Epigenome", "Metabolome", "Lipidome",
                           "Glycome", "Genome", "Histology / Morphology"],
                "prompt": """(list of strings) — molecular layers measured or analysed spatially in the article. Choose from:
   {values}""",
            },
        ],
    },
}


def data_dir(domain: str) -> Path:
    return ROOT / "data" / domain


def _quoted(values):
    return ", ".join(f'"{v}"' for v in values)


def system_prompt(domain: str) -> str:
    d = DOMAINS[domain]
    tags = "\n".join(f'   - "{k}" — {v}' for k, v in d["tags"].items())
    extra = ""
    for i, f in enumerate(d["extra_fields"], start=9):
        text = f["prompt"].format(omics=f.get("omics", ""), values=_quoted(f["values"]))
        extra += f'{i}. "{f["name"]}": {text}\n\n'
    return f"""You are an expert biomedical annotator specializing in {d["subject"]} literature. Your task is to analyze a PubMed article (title + abstract + MeSH terms + keywords) and classify it into structured labels.

For each article, output a JSON object with the following fields:

1. "category": (string, one of the below) — main article type
   - "Research" — original research with data analysis and biological findings
   - "Review" — comprehensive review/survey/perspective
   - "Technology" — new experimental tech, computational method, or software tool
   - "Data Resource" — database, atlas, benchmark dataset
   - "Benchmark" — systematic method comparison
   - "Protocol" — experimental protocol or guide

2. "tags": (list of strings) — data analysis METHODS used in the article. Choose from the list below. Only include tags explicitly mentioned or clearly implied. Max 4 tags.
{tags}

3. "technology": (list of strings) — spatial profiling TECHNOLOGIES involved. Choose from the list below. Max 3.
   - {_quoted(d["technologies"])}
   If none of the above match clearly, output an empty list [].

4. "biological_topic": (string or null) — primary application domain. Choose from:
   {_quoted(BIOLOGICAL_TOPICS)}
   If unclear or not applicable, output null.

5. "has_new_data": (bool) — whether the article produced new experimental spatial data

6. "has_code": (bool) — whether the article provides code, software, or web tool

7. "is_preprint": (bool) — whether the article appears to be a preprint

8. "confidence": (string, one of "high", "medium", "low") — your confidence in this annotation

{extra}Output ONLY valid JSON, no other text."""


def user_prompt_template(domain: str) -> str:
    d = DOMAINS[domain]
    n = 8 + len(d["extra_fields"])
    return f"""Analyze the following PubMed article for {d["subject"]} annotation:

Title: {{title}}

Abstract: {{abstract}}

MeSH Terms: {{mesh_terms}}

Keywords: {{keywords}}

Return a JSON object with the {n} fields as specified in the system prompt."""


def required_fields(domain: str) -> list:
    base = ["category", "tags", "technology", "biological_topic",
            "has_new_data", "has_code", "is_preprint", "confidence"]
    return base + [f["name"] for f in DOMAINS[domain]["extra_fields"]]
