"""Romanian voice-generation presets.

Presets only adjust supported generation parameters; they do not change speaker identity
or guarantee a particular acting style.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class VoicePreset:
    name: str
    description: str
    speed: float


_PRESETS = {
    "Narator": VoicePreset("Narator", "Rostire clară, echilibrată, potrivită pentru prezentări.", 1.00),
    "Audiobook": VoicePreset("Audiobook", "Ritm mai lent pentru ascultare îndelungată.", 0.92),
    "Documentar": VoicePreset("Documentar", "Ritm calm și constant pentru texte informative.", 0.96),
    "Reclamă": VoicePreset("Reclamă", "Ritm puțin mai alert pentru mesaje promoționale.", 1.08),
    "Conversație": VoicePreset("Conversație", "Ritm apropiat de vorbirea obișnuită.", 1.02),
    "Voce expresivă": VoicePreset("Voce expresivă", "Ritm moderat; expresivitatea depinde de model și de text.", 0.98),
}


def list_presets():
    """Return preset names in the order shown in the interface."""
    return tuple(_PRESETS)


def get_preset(name: str) -> VoicePreset:
    """Return a preset or raise ValueError for an unknown name."""
    try:
        return _PRESETS[name]
    except KeyError as exc:
        raise ValueError(f"Preset vocal necunoscut: {name}") from exc
