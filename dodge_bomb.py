import os
import random
import sys
import time

import pygame as pg


WIDTH, HEIGHT = 1100, 650  # 画面の幅と高さ
os.chdir(os.path.dirname(os.path.abspath(__file__)))
DELTA = {  # 練習1　押下キーと移動量の対応辞書
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, +5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (+5, 0),
}


def check_bound(rct: pg.Rect) -> tuple[bool, bool]:  # 練習3　はみ出し判定
    """
    引数：こうかとんRect or 爆弾Rect
    戻り値：タプル（横方向判定、縦方向判定）
    画面内ならTrue,画面外ならFalse
    """
    yoko, tate = True, True
    if rct.left < 0 or WIDTH < rct.right:
        yoko = False
    if rct.top < 0 or HEIGHT < rct.bottom:
        tate = False
    return yoko, tate


def gameover(screen: pg.Surface) -> None:  # 演習1 Game Over画面作成
    """
    引数：screen（画面Surface）
    戻り値：なし
    半透明の黒画面に「Game Over」と泣いているこうかとんを表示し、5秒間停止する
    """
    # 半透明の黒い画面を作成
    black_img = pg.Surface((WIDTH, HEIGHT))
    pg.draw.rect(black_img, (0, 0, 0), pg.Rect(0, 0, WIDTH, HEIGHT))
    black_img.set_alpha(200)  # 透明度

    # 「Game Over」の文字を作成
    fonto = pg.font.Font(None, 80)
    txt = fonto.render("Game Over", True, (255, 255, 255))
    txt_rct = txt.get_rect()
    txt_rct.center = int(WIDTH / 2), int(HEIGHT / 2)
    black_img.blit(txt, txt_rct)

    # 文字の左右に泣いているこうかとんを配置
    kk_cry_img = pg.image.load("fig/8.png")
    kk_rct = kk_cry_img.get_rect()
    kk_rct.center = WIDTH / 2 - 200, HEIGHT / 2
    black_img.blit(kk_cry_img, kk_rct)
    kk_rct.center = WIDTH / 2 + 200, HEIGHT / 2
    black_img.blit(kk_cry_img, kk_rct)

    screen.blit(black_img, [0, 0])  # 1.黒い描画
    screen.blit(txt, txt_rct)  # 2.GameOverの表示
    pg.display.update()
    time.sleep(5)  # 5秒間表示


def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:  # 演習2
    """
    引数：なし
    戻り値：タプル（bb_imgs, bb_accs）
    bb_imgs：10段階の大きさの爆弾Surfaceのリスト
    bb_accs：10段階の加速度のリスト
    """
    bb_imgs = []
    bb_accs = [a for a in range(1, 11)]
    for r in range(1, 11):
        bb_img = pg.Surface((20 * r, 20 * r))
        pg.draw.circle(bb_img, (255, 0, 0), (10 * r, 10 * r), 10 * r)
        bb_imgs.append(bb_img)
        bb_img.set_colorkey((0, 0, 0))
    return bb_imgs, bb_accs


def draw_time(screen: pg.Surface, tmr: int) -> None:  # 演習5 追加機能1
    """
    引数：screen（画面Surface）、tmr（経過フレーム数）
    戻り値：なし
    画面左上に生存時間（秒）を表示する
    """
    sec = tmr / 50  # 50fpsなのでフレーム数を秒に変換
    fonto = pg.font.Font(None, 50)
    txt = fonto.render(f"Time: {sec:.1f}", True, (0, 0, 0))
    screen.blit(txt, [10, 10])


def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:  # 演習3
    """
    引数：なし
    戻り値：移動量タプルをキー、こうかとんSurfaceを値とする辞書
    飛ぶ方向に従ってこうかとん画像を切り替えるために使用する
    """
    kk_img = pg.image.load("fig/3.png")  # 左向き
    kk_flip = pg.transform.flip(kk_img, True, False)  # 右向き
    kk_dict = {
        (0, 0): pg.transform.rotozoom(kk_img, 0, 0.9),  # 静止
        (-5, 0): pg.transform.rotozoom(kk_img, 0, 0.9),  # 左
        (-5, -5): pg.transform.rotozoom(kk_img, -45, 0.9),  # 左上
        (-5, +5): pg.transform.rotozoom(kk_img, 45, 0.9),  # 左下
        (+5, 0): pg.transform.rotozoom(kk_flip, 0, 0.9),  # 右
        (+5, -5): pg.transform.rotozoom(kk_flip, 45, 0.9),  # 右上
        (+5, +5): pg.transform.rotozoom(kk_flip, -45, 0.9),  # 右下
        (0, -5): pg.transform.rotozoom(kk_flip, 90, 0.9),  # 上
        (0, +5): pg.transform.rotozoom(kk_flip, -90, 0.9),  # 下
    }
    return kk_dict


def calc_orientation(
    org: pg.Rect, dst: pg.Rect, current_xy: tuple[float, float]
) -> tuple[float, float]:  # 演習4
    """
    引数：org(爆弾Rect),dst(こうかとんRect),current_xy(今の移動方向)
    戻り値：orgからdstへ向かう,ノルム√50の方向ベクトル
    ただし、距離が300未満ならcurrent_xyをそのまま返す
    """
    # ① 差ベクトル（爆弾 → こうかとん）
    x_diff = dst.centerx - org.centerx
    y_diff = dst.centery - org.centery
    # ② 差ベクトルのノルム（長さ）
    norm = (x_diff**2 + y_diff**2) ** 0.5
    # ③ 近すぎるときは、前の方向のまま進む（慣性）
    if norm < 300:
        return current_xy
    # ④ ノルムが√50になるように正規化する
    vx = x_diff / norm * 50**0.5
    vy = y_diff / norm * 50**0.5
    return vx, vy


def main() -> None:
    """
    ゲームのメイン処理
    こうかとんを矢印キーで操作し、追従してくる爆弾から逃げる
    """
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")

    # こうかとんの初期設定
    kk_img = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200

    # 練習2 爆弾の初期設定（ランダムな位置に配置）
    bb_img = pg.Surface((20, 20))
    pg.draw.circle(bb_img, (255, 0, 0), (10, 10), 10)
    bb_img.set_colorkey((0, 0, 0))
    bb_rct = bb_img.get_rect()
    bb_rct.centerx = random.randint(0, WIDTH)
    bb_rct.centery = random.randint(0, HEIGHT)
    vx = +5  # 練習2 爆弾の速度x
    vy = +5  # 練習2 爆弾の速度y

    clock = pg.time.Clock()
    tmr = 0  # 経過フレーム数

    bb_imgs, bb_accs = init_bb_imgs()  # 演習2 爆弾の拡大・加速用リスト
    kk_imgs = get_kk_imgs()  # 演習3 向き別こうかとん画像
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
        if kk_rct.colliderect(bb_rct):  # 練習4　こうかとん&爆弾の衝突
            print("ゲームオーバー")
            gameover(screen)
            return
        screen.blit(bg_img, [0, 0])
        key_lst = pg.key.get_pressed()

        # 演習4 爆弾をこうかとんに追従させる
        vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))
        # 演習2 時間経過（10秒ごと）で爆弾を加速・拡大する
        avx = vx * bb_accs[min(tmr // 500, 9)]
        avy = vy * bb_accs[min(tmr // 500, 9)]
        bb_img = bb_imgs[min(tmr // 500, 9)]
        bb_rct.width = bb_img.get_rect().width
        bb_rct.height = bb_img.get_rect().height

        # こうかとんの移動
        sum_move = [0, 0]
        for key, mv in DELTA.items():  # 練習1　DELTAの定義を使って移動
            if key_lst[key]:
                sum_move[0] += mv[0]
                sum_move[1] += mv[1]
        kk_rct.move_ip(sum_move)
        kk_img = kk_imgs[tuple(sum_move)]  # 演習3 移動方向に応じた画像
        if check_bound(kk_rct) != (True, True):  # 練習3 位置を戻す
            kk_rct.move_ip(-sum_move[0], -sum_move[1])
        screen.blit(kk_img, kk_rct)

        # 爆弾の移動
        bb_rct.move_ip(avx, avy)  # 練習2　移動
        yoko, tate = check_bound(bb_rct)  # 練習3　爆弾の折り返し
        if not yoko:
            vx *= -1
        if not tate:
            vy *= -1
        screen.blit(bb_img, bb_rct)  # 練習2 表示

        draw_time(screen, tmr)  # 演習5 生存時間の表示
        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
