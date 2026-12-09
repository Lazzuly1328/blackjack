cards = []  # トランプのデフォルト
for suit in ['♠', '♥', '♦', '♣']:
    for rank in range(1, 14):
        cards.append((suit, rank))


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