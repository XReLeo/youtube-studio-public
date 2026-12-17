from brand import *


class Intro(BeatScene):
    def construct(self):
        with self.beat("intro-1"):
            card = title_card(self.t("title"))
            self.play(reveal_card(card))
        self.play(leave(card))
