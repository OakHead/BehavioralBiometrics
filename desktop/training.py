"""One source of truth for live hints and the end-of-training check."""
from dataclasses import dataclass
from detection import MIN_SAMPLES


@dataclass(frozen=True)
class TrainingProgress:
    keyboard: int
    mouse: int
    has_map: bool

    @classmethod
    def from_profile(cls, profile):
        data = profile or {}
        # In legacy profiles only the newly enrolled four-feature rows count.
        mouse = data.get('mouse_enrollment', data.get('mouse', ()))
        return cls(len(data.get('keyboard', ())), len(mouse), bool(data.get('approved_heatmaps')))

    @property
    def typing_ready(self):
        return self.keyboard >= MIN_SAMPLES

    @property
    def mouse_ready(self):
        return self.mouse >= MIN_SAMPLES and self.has_map

    @property
    def ready(self):
        return self.typing_ready and self.mouse_ready

    def hint(self, running):
        if self.ready:
            return ('Both look good. Keep using your PC until the timer ends.' if running else
                    'You have enough activity. Finish the session to prepare your profile.')
        if self.typing_ready:
            return 'Typing looks good. Move your mouse a bit more.'
        if self.mouse_ready:
            return 'Mouse movement looks good. Type a few more words.'
        return 'Type and move your mouse as you normally would.'

    @property
    def typing_label(self):
        return 'Ready' if self.typing_ready else f'{self.keyboard} of {MIN_SAMPLES}'

    @property
    def mouse_label(self):
        if self.mouse_ready:
            return 'Ready'
        return 'Map needed' if self.mouse >= MIN_SAMPLES else f'{self.mouse} of {MIN_SAMPLES}'
