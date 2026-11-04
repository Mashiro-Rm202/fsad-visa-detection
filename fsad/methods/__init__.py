"""Method registry. Heavy dependencies are imported lazily."""


def build_method(name: str, **opts):
    if name == "template_diff":
        from fsad.methods.template_diff import TemplateDiff as cls
    elif name == "autoencoder":
        from fsad.methods.autoencoder import AutoEncoderAD as cls
    elif name == "anomalydino":
        from fsad.methods.anomalydino import AnomalyDINO as cls
    elif name == "anomalyclip":
        from fsad.methods.anomalyclip import AnomalyCLIPAD as cls
    elif name == "official_anomalydino":
        from fsad.methods.official_anomalydino import OfficialAnomalyDINO as cls
    else:
        raise ValueError(f"Unknown method '{name}'. Choose from {METHODS}")
    return cls(**opts)


METHODS = ["template_diff", "autoencoder", "anomalydino", "anomalyclip", "official_anomalydino"]
