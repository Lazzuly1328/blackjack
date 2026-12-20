import random


cards = []  # トランプのデフォルト
for suit in ['♠', '♥', '♦', '♣']:
    for rank in range(1, 14):
        cards.append((suit, rank))


def make_deck():
    return random.sample(cards, len(cards))  # 順番をシャッフルしたcards


def card_label(card):  # カードのラベル表示
    suit, rank = card
    if rank == 1:
        rank = "A"
    elif rank == 11:
        rank = "J"
    elif rank == 12:
        rank = "Q"
    elif rank == 13:
        rank = "K"
    else:
        rank = str(rank)
    return suit + ":" + rank


def card_value(card):  # ハンドのランクの計算用の関数
    suit, rank = card  # 引数のタプルからランクのみを取り出す
    if rank == 1:  # Aは11として扱う
        return 11
    elif rank in (11, 12, 13):  # 絵札は10として扱う
        return 10
    else:  # それ以外はそのまま返す
        return rank


def Deal(decks, enemy, players):  # 最初に2枚カードを配る処理
    if enemy.banker:  # 対戦相手が親（バンカー）の時。バンカーは最後にカードが配られる
        order = players
    else:  # プレイヤーがバンカーの時
        order = players[::-1]
    for chara in order:  # 全員の伏せ札
        chara.Draw(decks)
    for chara in order:  # 全員の公開札
        chara.Draw(decks)


def hands_result(hole, up):  # ハンドのランクの合計値を返す関数
    all_hands = hole + up  # ハンドを全てまとめたリスト
    totals = []  # ハンドのランク情報を仮保存するリスト
    for card in all_hands:  # 計算用スコアにフィルターする処理
        score = card_value(card)
        totals.append(score)  # スコア計算用に変換されたランク情報をリストに加える
    while 11 in totals:  # リストにAがある場合の処理
        if sum(totals) > 21:  # もしA込みでバーストしていたらAを1として扱う
            totals.remove(11)  # この処理を、11扱いのAが無くなるか、
            totals.append(1)  # バーストじゃなくなるまで繰り返す
        else:  # バーストしてなかったらAは11の扱いのまま
            return sum(totals)  # 合計値を返す
    return sum(totals)  # Aがない場合 or Aを全部1点扱いしている場合


def Open_result(up, view=False):  # アップカードの表示上の合計値の処理。viewは
    total = 0  # 合計値
    for card in up:  # upカードのリストから一枚ずつ取り出して処理していく
        if card[1] == 1:  # 取り出したカードの値が1の場合
            total += 1  # そのまま合計値に1を足す
        else:  # それ以外の場合はその数値分そのまま足す
            total += card_value(card)
    if view and total <= 10 and any(card[1] == 1 for card in up):  # view起動状態、かつアップカード合計値が10以下、かつアップカードにAがある場合
        total += 10
    return total