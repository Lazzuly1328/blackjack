from cards import card_label


class Character:  # プレイヤーを管理するクラス
    def __init__(self, name, chips, is_player=False):
        self.name = name  # 名前
        self.chips = chips  # チップ残量
        self.start_chips = chips
        self.bet = 0  # ベット額
        self.round_bet = 0
        self.paid = 0
        self.all_in = False
        self.d_down = False  # ダブルダウン判定
        self.b_up = False
        self.extra = 0
        self.is_player = is_player  # プレイヤーか対戦相手か
        self.bust = False
        self.fold = False
        self.open20 = False
        self.blackjack = False
        self.win = False
        self.hole = []
        self.up = []

    def Draw(self, decks):  # カードをハンドに加える処理
        draw = decks.pop()
        if not self.hole:
            self.hole.append(draw)  # 1枚目は伏せハンドとして加える
            if self.is_player:
                print(f"Your draw is ... {card_label(draw)}")
            else:
                print("Enemy draws ... ??")    
        else:
            self.up.append(draw)  # 2枚目以降は公開ハンドとして加える
            if self.is_player:
                print(f"Your draw is ... {card_label(draw)}")    
            else:
                print(f"Enemy draws ... {card_label(draw)}")    


class Boss(Character):  # 対戦相手を管理するクラス
    def __init__(self, name, chips, levels, boss_unleashed=False):
        super().__init__(name, chips)
        self.levels = levels
        self.banker = False
        self.overconfidence = 0.00
        self.boss_unleashed = boss_unleashed

    def Unleash(self):  # 上位のEXステージに進出時の処理
        self.chips = 50  # 対戦相手のチップを50枚にする
        self.boss_unleashed = True  # 上位ステージに切り替え