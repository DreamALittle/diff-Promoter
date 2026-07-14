# 定义核心酶本体知识库字典
ENZYME_ONTOLOGY = {
    # 案例 1: LAAD 酶
    "LAAD": {
        "identity": "Providencia_FAD_Oxidoreductase",
        "biophysical_profile": {
            "localization": "Membrane_Bound",
            "cofactor": "FAD_Dependent",
            "folding_speed": "Slow",
            "risk_factors": ["Aggregation", "Oxidative_Stress", "Translocation_Congestion"],
        },
        "design_constraints": {
            "class_range": [4, 5],
            "target_flux": "Moderate",
            "safety_threshold": 0.8,
        },
        "scientific_rationale": (
            "作为膜结合 FAD 依赖酶，过强表达会导致膜转运拥堵、"
            "辅因子消耗增加与氧化压力上升，因此建议使用中等强度区间。"
        ),
    },

    # 案例 2: MIOX 酶
    "MIOX": {
        "identity": "Myo-inositol oxygenase",
        "biophysical_profile": {
            "localization": "Cytoplasmic",
            "cofactor": "Iron_Dependent",
            "folding_speed": "Very_Slow",
            "risk_factors": ["Inclusion_Bodies", "Protein_Misfolding"],
        },
        "design_constraints": {
            "class_range": [2, 3],
            "target_flux": "High_Sustained",
            "safety_threshold": 0.6,
        },
        "scientific_rationale": (
            "MIOX 在大肠杆菌中较易聚集，通常需要在较高表达与折叠负担之间平衡，"
            "因此推荐 Class 2-3。"
        ),
    },

    # 案例 3: Ino1 酶
    "Ino1": {
        "identity": "Inositol-3-phosphate synthase",
        "biophysical_profile": {
            "localization": "Cytoplasmic",
            "cofactor": "NAD_Dependent",
            "folding_speed": "Fast",
            "risk_factors": ["Pathway_Bottleneck"],
        },
        "design_constraints": {
            "class_range": [1, 2],
            "target_flux": "Maximal",
            "safety_threshold": 0.95,
        },
        "scientific_rationale": (
            "Ino1 属于通路上游限速步骤，通常更偏向高强度启动子以保证底物流量。"
        ),
    },
}


def get_class_range(enzyme_name):
    """从知识库读取目标酶的推荐强度区间。"""
    enzyme_data = ENZYME_ONTOLOGY.get(enzyme_name)
    if enzyme_data:
        return enzyme_data["design_constraints"]["class_range"]
    return [3, 4]
