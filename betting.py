from characters import Character, Boss


# ベッティング処理。actorとベッティング額が渡される。extraはダブルダウンやブラストアップによる追加支払い分
def Pay_bet(actor, amount, extra=0):
    actor.extra += extra
    actor.chips -= amount + extra  # 所持チップが減る計算
    actor.bet += amount  # ターン毎のベット額
    actor.round_bet += amount  # ラウンド毎のベット額
    actor.paid += amount + extra  # 支払い総額の計算