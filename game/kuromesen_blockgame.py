import cv2
import mediapipe as mp
mp_face_detection = mp.solutions.face_detection
mp_drawing = mp.solutions.drawing_utils
import math
import pygame
from pygame.locals import *
import pygame.mixer

# パラメータ指定
# カメラ指定
cap = cv2.VideoCapture(0)

# ゲームの初期化
pygame.init()
pygame.key.set_repeat(10)

# フレームレート
FRAMERATE = 30

# フォント
FONT = 'notosanscjkjp'
ORI_FONT = 'KFhimajiFUDE/KFhimajiFUDE.otf'

# ゲーム画面のサイズ
WIDTH, HEIGHT = 1244, 700
SCREEN = Rect(0, 0, WIDTH, HEIGHT)

# メインメニューの倍率
MAINRAT = 0.598

# フィールド画面のサイズ
F_WIDTH, F_HEIGHT = 700, 550
FIELD = Rect((WIDTH - F_WIDTH)/2, HEIGHT - F_HEIGHT, F_WIDTH, F_HEIGHT)

# ブロックのサイズと配置
BLOCK_WIDTH = 60
BLOCK_HEIGHT = 25
BLOCK_ROWS = 5
BLOCK_COLS = 10

# ボールのサイズと速度
BALL_RADIUS = 7
BALL_SPEED = 5
BALL_SPEED_RAT = 1.04

# バーのサイズと配置
BAR_WIDTH = 200
BAR_HEIGHT = 25

# バーの判定
BAR_RANGE_WIDGH = 10
BAR_RANGE_HEIGHT = BALL_RADIUS + 50

# バーの着せ替え
bar_list = ["bar2.png", "dot.png", "3d_glass.png"]
BAR_INDEX = 0

# BGM設定
MAIN_BGM = pygame.mixer.Sound("楽しく軽快に.mp3")

# ボリューム
BGM_VOLUME = 5
SE_VOLUME = 5

# ゲーム画面の作成
screen = pygame.display.set_mode(SCREEN.size)
pygame.display.set_caption("ブロック崩しゲーム")

# 時間管理
clock = pygame.time.Clock()

# キー入力パターン
NONE = 0
LEFT = 1
RIGHT = 2
A_BUTTON = 3

# 画面番号
END_GAME = 0
TITLE = 1
MAINMENU = 2
MODE = 3
BLOCK_GAME_EASY = 4
BLOCK_GAME_NORMAL = 5
BLOCK_GAME_HARD = 6
OPTION = 7

# ハイスコア管理
high_score = [-1, -1, -1, -1, -1]


# 顔のクラス
class Face(pygame.sprite.Sprite):
    # 初期化
    def __init__(self):
        pygame.sprite.Sprite.__init__(self)
        self.image = pygame.Surface((1, 1))
        self.rect = self.image.get_rect()
        self.lands = [[0, 0], [0, 0], [0, 0], [0, 0], [0, 0], [0, 0]]
        self.angle = 0
        self.eye_x = 0
        self.eye_y = 0
        self.key = 0
        self.prekey = 0
        self.count = 0

    # OpenCVの画像をPygame用に変換
    def convert_opencv_img_to_pygame(self, opencv_image):
        rgb_image = cv2.cvtColor(opencv_image, cv2.COLOR_BGR2RGB).swapaxes(0, 1)
        # OpenCVの画像を元にPygameのSurfaceを生成
        pygame_image = pygame.surfarray.make_surface(rgb_image)

        return pygame_image
    
    # 角度抽出
    def get_angle(self, x1,y1,x2,y2):
        if x1==x2:
            return 90
        else:
            a = (y1-y2)/(x1-x2)
        return 180*math.atan(a)/math.pi
        
    # 状態更新
    def update(self, cvimage, detection):
        
        image_width = len(cvimage[0])
        image_height = len(cvimage)
        face_place = detection.location_data.relative_bounding_box
        face_xmin = int(image_width*face_place.xmin)
        face_xmax = int(image_width*face_place.xmin) + int(image_width*face_place.width)
        face_ymin = int(image_height*face_place.ymin)
        face_ymax = int(image_height*face_place.ymin) + int(image_height*face_place.height)


        # 画像を顔で切り取り
        if face_ymin < face_ymax - 10 and face_xmin < face_xmax - 10:
            cvimage = cvimage[max(0, face_ymin):min(image_height, face_ymax), max(0, face_xmin):min(image_width, face_xmax)]
        
        # 画像を反転
        cvimage = cv2.flip(cvimage, 1)
        
        self.image = self.convert_opencv_img_to_pygame(cvimage)
        lands_pre = detection.location_data.relative_keypoints
        for i in range(6):
            self.lands[i][0] = lands_pre[i].x
            self.lands[i][1] = lands_pre[i].y
          
        # 顔の角度や位置を取得
        self.angle = self.get_angle(self.lands[0][0], self.lands[0][1], self.lands[1][0], self.lands[1][1])
        
        
        # 目の位置を取得
        self.eye_x = (face_xmax - int(image_width*(self.lands[0][0] + self.lands[1][0])/2))/2
        self.eye_y = (int(image_height*(self.lands[0][1] + self.lands[1][1])/2) - face_ymin)/2
        self.eye_x_rat = self.eye_x/len(cvimage[0])*2
        self.eye_y_rat = self.eye_y/len(cvimage)*2
        
        # 入力を取得
        self.prekey = self.key
        if max(self.lands[4][1], self.lands[5][1]) < min(self.lands[0][1], self.lands[1][1]) and self.count == 0:
            self.key = A_BUTTON
            self.count = 15
        elif self.angle > 15:
            self.key = LEFT
        elif self.angle < -15:
            self.key = RIGHT
        else:
            self.key = NONE

        self.count = max(self.count - 1, 0)
            
        self.image = pygame.transform.scale(self.image, (self.image.get_width()/2, self.image.get_height()/2))
        self.rect = self.image.get_rect()
  
# スコアのクラス      
class Score():

    def __init__(self):
        # 初期化
        self.font = pygame.font.Font(ORI_FONT, 50)
        self.score = 0
        self.scorex = SCREEN.left + 50
        self.scorey = SCREEN.top + 50
        self.time = 184*FRAMERATE
        self.timex = SCREEN.centerx - self.font.size("0:00")[0]/2
        self.timey = SCREEN.top + 50
        self.timeup = False
        self.image = pygame.Surface(SCREEN.size)
        self.ball = pygame.image.load("block_game/ball.png")
        self.ball = pygame.transform.scale(self.ball, (50, 50))
        self.ball_text = "×0"
        self.ball_img = self.font.render(self.ball_text, True, (0, 0, 0))
        self.back_img = pygame.image.load("block_game/back.png")
        self.back_img1 = pygame.transform.scale(self.back_img, (380, 80))
        self.back_img2 = pygame.transform.scale(self.back_img, (200, 80))
        self.back_img3 = pygame.transform.scale(self.back_img, (190, 80))

        # 効果音
        self.numsound = pygame.mixer.Sound("効果音/Countdown03-5.mp3")
        self.startsound = pygame.mixer.Sound("効果音/Countdown03-6.mp3")
        self.bgm = pygame.mixer.Sound("効果音/くまのプーさんのホームランダービーBGM ハランデイイ.mp3")
        self.numsound.set_volume(0.81*SE_VOLUME/5)
        self.startsound.set_volume(0.81*SE_VOLUME/5)
        self.bgm.set_volume(0.6*BGM_VOLUME/5)

    # 残り時間を管理
    def update(self):
        self.time -= 1
        if self.time == 0:
            self.timeup = True
        self.ball_img = self.font.render(self.ball_text, True, (0, 0, 0))

    # ３，２，１，Startで表示する画像を作成
    def get_img(self,t):
        width = self.image.get_width()
        height = self.image.get_height()
        if t > 24:
            return self.image.subsurface((0, height*(t - 25)/5, width, height*(30 - t)/5)), height*(t - 25)/10
        elif t > 14:
            self.image.set_alpha((t - 14)*25)
            self.image = pygame.transform.scale(self.image, (width*(1 + (24 - t)/30), height*(1 + (24 - t)/30)))
            return self.image, 0
        else:
            self.image.set_alpha(0)
            return self.image, 0

    # スコア、時間、ボール残数、３，２，１，Startを表示
    def draw(self, screen):

        # スコア、時間、ボール残数表示
        screen.blit(self.back_img1, (self.scorex - 15, self.scorey - 15))
        screen.blit(self.back_img2, (SCREEN.centerx - 110, SCREEN.top + 35))
        screen.blit(self.back_img3, (SCREEN.right - 215, SCREEN.top + 35))
        score_img1 = self.font.render("すこあ:", True, (0, 0, 0))
        score_img2 = self.font.render(str(self.score), True, (0, 0, 0))
        screen.blit(score_img1, (self.scorex, self.scorey))
        screen.blit(score_img2, (self.scorex + 350 - self.font.size(str(self.score))[0], self.scorey))
        screen.blit(self.ball, (SCREEN.right - 200, SCREEN.top + 50))
        screen.blit(self.ball_img, (SCREEN.right - 145, SCREEN.top + 50))
        if self.time > 180*FRAMERATE:
            time_img = self.font.render(str(int(180*FRAMERATE/60/FRAMERATE)) + ":" + str(int(180*FRAMERATE/FRAMERATE)%60).zfill(2), True, (0, 0, 0))
        else:
            time_img = self.font.render(str(int(self.time/60/FRAMERATE)) + ":" + str(int(self.time/FRAMERATE)%60).zfill(2), True, (0, 0, 0))
        screen.blit(time_img, (self.timex, self.timey))

        # ３を表示
        if self.time < 183*FRAMERATE and self.time >= 182*FRAMERATE:
            self.image = pygame.image.load("block_game/three.png").convert_alpha()
            self.image = pygame.transform.scale(self.image, (167, 200)) #(792, 947)
            self.image, self.h = self.get_img(self.time - 182*FRAMERATE)
            self.rect = self.image.get_rect()
            self.rect.center = SCREEN.center
            screen.blit(self.image, (self.rect.left, self.rect.top + self.h))
            if self.time % FRAMERATE == 29:
                self.numsound.play()

        # ２を表示
        if self.time < 182*FRAMERATE and self.time >= 181*FRAMERATE:
            self.image = pygame.image.load("block_game/two.png").convert_alpha()
            self.image = pygame.transform.scale(self.image, (162, 200)) #(792, 976)
            self.image, self.h = self.get_img(self.time - 181*FRAMERATE)
            self.rect = self.image.get_rect()
            self.rect.center = SCREEN.center
            screen.blit(self.image, (self.rect.left, self.rect.top + self.h))
            if self.time % FRAMERATE == 29:
                self.numsound.play()
            
        # １を表示
        if self.time < 181*FRAMERATE and self.time >= 180*FRAMERATE:
            self.image = pygame.image.load("block_game/one.png").convert_alpha()
            self.image = pygame.transform.scale(self.image, (123, 200)) #(585,950)
            self.image, self.h = self.get_img(self.time - 180*FRAMERATE)
            self.rect = self.image.get_rect()
            self.rect.center = SCREEN.center
            screen.blit(self.image, (self.rect.left, self.rect.top + self.h))
            if self.time % FRAMERATE == 29:
                self.numsound.play()

        # Startを表示
        if self.time < 180*FRAMERATE and self.time >= 179*FRAMERATE:
            self.image = pygame.image.load("block_game/start.png").convert_alpha()
            self.image = pygame.transform.scale(self.image, (600, 300)) #(680, 340)
            self.image, self.h = self.get_img(self.time - 179*FRAMERATE)
            self.rect = self.image.get_rect()
            self.rect.center = SCREEN.center
            screen.blit(self.image, (self.rect.left, self.rect.top + self.h))
            if self.time % FRAMERATE == 29:
                self.startsound.play()
                self.bgm.play()

# バーのクラス
class Bar(pygame.sprite.Sprite):

    # 初期化
    def __init__(self, filename, face):
        pygame.sprite.Sprite.__init__(self)
        self.width = BAR_WIDTH
        self.height = BAR_HEIGHT
        self.image_const = pygame.image.load(filename).convert_alpha()
        self.image_const = pygame.transform.scale(self.image_const, (self.width,self.height))
        self.rect = self.image_const.get_rect()
        self.rect.centerx = FIELD.centerx
        self.rect.centery = FIELD.bottom - 95
        self.face = face
        self.angle = 0
        self.x = self.rect.centerx
        self.y = self.rect.centery
        self.dx = 0
        
    # 位置・角度の更新
    def update(self):
        self.angle = self.face.angle
        self.image = pygame.transform.rotate(self.image_const, self.angle)
        
        # 角度でバーを移動
        if self.face.angle < -20:
            self.dx = 10
        elif self.face.angle < -10:
            self.dx = 5
        elif self.face.angle > 20:
            self.dx = -10
        elif self.face.angle > 10:
            self.dx = -5
        else:
            self.dx = 0
            
        self.x += self.dx

        # 画面端の処理
        if self.x < FIELD.left + self.width/2:
            self.x = FIELD.left + self.width/2
            self.dx = 0
        if self.x > FIELD.right - self.width/2:
            self.x = FIELD.right - self.width/2
            self.dx = 0
            
        self.rect.centerx = self.x - self.width*(math.cos(math.radians(self.angle)) - 1)/2 - self.height*abs(math.sin(math.radians(self.angle))/2)
        self.rect.centery = self.y - self.width*abs(math.sin(math.radians(self.angle)))/2 - self.height/2*(math.cos(math.radians(self.angle)) - 1)
            
        self.face.rect.center = (self.x, self.y)
    
    # メインメニューでの位置・角度計算
    def main_update(self):
        self.angle = self.face.angle
        self.image = pygame.transform.rotate(self.image_const, self.angle)
        self.x = self.face.rect.centerx
        self.y = self.face.rect.centery
        self.rect.centerx = self.x - self.width*(math.cos(math.radians(self.angle)) - 1)/2 - self.height*abs(math.sin(math.radians(self.angle))/2)
        self.rect.centery = self.y - self.width*abs(math.sin(math.radians(self.angle)))/2 - self.height/2*(math.cos(math.radians(self.angle)) - 1)
        
# ボールのクラス
class Ball(pygame.sprite.Sprite):

    # 初期化
    def __init__(self, filename, bar, blocks, face, score, num, level):
        pygame.sprite.Sprite.__init__(self)
        self.rad = BALL_RADIUS
        self.image = pygame.image.load(filename).convert_alpha()
        self.image = pygame.transform.scale(self.image, (2*self.rad,2*self.rad))
        self.rect = self.image.get_rect()
        self.dx = self.dy = 0
        self.bar = bar
        self.rw = BAR_RANGE_WIDGH
        self.rh = BAR_RANGE_HEIGHT
        self.blocks = blocks
        self.face = face
        self.score = score
        self.update = self.start
        self.count = 0
        self.time = FRAMERATE*5
        self.num = num
        self.level = level
        self.score.ball_text = "×" + str(num)

        # 効果音
        self.startsound = pygame.mixer.Sound("効果音/ナイフを投げる.mp3")
        self.hit_bar = pygame.mixer.Sound("効果音/Motion-Pop15-1.mp3")
        self.hit_block = pygame.mixer.Sound("効果音/Motion-Pop06-2.mp3")
        self.fall = pygame.mixer.Sound("効果音/しょげる.mp3")
        self.startsound.set_volume(0.7*SE_VOLUME/5)
        self.hit_bar.set_volume(0.5*SE_VOLUME/5)
        self.hit_block.set_volume(0.7*SE_VOLUME/5)
        self.fall.set_volume(0.8*SE_VOLUME/5)


        
    # バーとボールの衝突判定
    def get_hit(self):
        x = self.rect.centerx - self.bar.x
        y = self.rect.centery - self.bar.y
        self.rw = BAR_RANGE_WIDGH
        self.rh = BAR_RANGE_HEIGHT
        sin = math.sin(math.radians(self.bar.angle))
        cos = math.cos(math.radians(self.bar.angle))
        X = self.bar.width/2 + self.rw
        Y = self.bar.height/2 + self.rad
        if Y - self.rh < -cos*y - sin*x and -cos*y - sin*x < Y and -X < cos*x - sin*y and cos*x - sin*y < X:
            return 1
        else:
            return 0
        
    # 速度ベクトルの回転
    def rotate(self, angle):
        sin = math.sin(math.radians(angle))
        cos = math.cos(math.radians(angle))
        self.dx, self.dy = cos*self.dx - sin*self.dy, sin*self.dx + cos*self.dy
        
    # 初期状態
    def start(self):
        self.rect.centerx = self.bar.x
        self.rect.bottom = self.bar.y - self.bar.height/2
        
        
        # 発射
        if self.face.key == A_BUTTON and self.score.time <= 180*FRAMERATE:
            self.startsound.play()
            self.dx = BALL_SPEED
            self.dy = -BALL_SPEED
            self.rotate(-self.face.angle)
            self.count = 10
            self.update = self.move
            
    # 動き        
    def move(self):

        self.rect.centerx += self.dx
        self.rect.centery += self.dy
        self.time -= 1

        # 加速
        if self.time == 0:
            self.time = FRAMERATE*5
            self.dx *= BALL_SPEED_RAT
            self.dy *= BALL_SPEED_RAT
            
        # 左側に衝突時
        if self.rect.left < FIELD.left:
            self.rect.left = FIELD.left
            self.dx = -self.dx
        
        # 右側に衝突時
        if self.rect.right > FIELD.right:
            self.rect.right = FIELD.right
            self.dx = -self.dx
        
        # 上側に衝突時
        if self.rect.top < FIELD.top:
            self.rect.top = FIELD.top
            self.dy = -self.dy
        
        # バーと衝突時
        if self.get_hit() == 1 and self.count == 0:
            speed = (self.dy**2 + self.dx**2)**0.5
            self.dx -= self.bar.dx
            self.rotate(self.bar.angle)
            self.dy = -self.dy
            self.rotate(-self.bar.angle)
            self.dx += self.bar.dx
            speed /= (self.dy**2 + self.dx**2)**0.5
            self.dx *= speed
            self.dy *= speed

            self.count = 30
            self.hit_bar.play()
            
        # 連続衝突回避
        self.count = max(self.count - 1, 0)
        
        # ボールを落としたとき
        if self.rect.top > FIELD.bottom:
            self.num -= 1
            self.score.ball_text = "×" + str(self.num)
            self.update = self.start
            if self.num > 0:
                self.fall.play()
            
        # ブロックと衝突したとき
        blocks_collided = pygame.sprite.spritecollide(self, self.blocks, True)

        # 衝突ブロックがある場合
        if blocks_collided:
            oldrect = self.rect
            for block in blocks_collided:
                self.hit_block.play()

                # ボールが左からブロックへ衝突した場合
                if oldrect.right - 2*self.dx <= block.rect.left:
                    self.rect.right = block.rect.left
                    self.dx = -self.dx

                # ボールが右からブロックへ衝突した場合
                if oldrect.left - 2*self.dx >= block.rect.right:
                    self.rect.left = block.rect.right
                    # x軸方向へ増加量を反転
                    self.dx = -self.dx

                # ボールが上からブロックへ衝突した場合
                if oldrect.bottom - 2*self.dy <= block.rect.top:
                    self.rect.bottom = block.rect.top
                    # ｙ軸方向へ増加量を反転
                    self.dy = -self.dy

                # ボールが下からブロックへ衝突した場合
                if oldrect.top - 2*self.dy >= block.rect.bottom:
                    self.rect.top = block.rect.bottom

                    # ｙ軸方向へ増加量を反転
                    self.dy = -self.dy
                
                # スコアを加算
                if self.level == 1:
                    self.score.score += 300
                elif self.level == 2:
                    self.score.score += 125
                else:
                    self.score.score += 60
          
# ブロックのクラス
class Block(pygame.sprite.Sprite):

    # 初期化
    def __init__(self, filename, x, y):
        pygame.sprite.Sprite.__init__(self)
        self.width = BLOCK_WIDTH
        self.height = BLOCK_HEIGHT
        self.image = pygame.image.load(filename).convert_alpha()
        self.image = pygame.transform.scale(self.image, (self.width,self.height))
        self.rect = self.image.get_rect()
        self.rect.left = FIELD.left + x * (self.rect.width + 5) + 30
        self.rect.top = FIELD.top + y * (self.rect.height + 5) + 30
              
# リザルト画面のクラス
class Result(pygame.sprite.Sprite):

    # 初期化
    def __init__(self, filename, score, ball):
        pygame.sprite.Sprite.__init__(self)

        # 色とフォント
        self.color = (255, 255, 255)
        self.font = pygame.font.Font(ORI_FONT, 50)

        # 全体を薄暗くする画像
        self.image = pygame.Surface(SCREEN.size)
        self.image.fill((0, 0, 0))
        self.image.set_alpha(180)
        self.rect = self.image.get_rect()
        self.rect.center = SCREEN.center

        # 終了
        self.end_font = pygame.font.Font(ORI_FONT, 100)
        self.end_text = "おしまい"
        self.end_img = self.end_font.render(self.end_text, True, (255, 0, 0))

        # SCORE
        self.score = score
        self.score_text = "すこあ:"
        self.score_img = self.font.render(self.score_text, True, self.color)
        self.score_pt_text = "てん"
        self.score_pt_img = self.font.render(self.score_pt_text, True, self.color)

        # 残り時間
        self.time_text = "じかん:"
        self.time_img = self.font.render(self.time_text, True, self.color)
        self.time_value_text = ""
        self.time_value_img = self.font.render(self.time_value_text, True, self.color)
        self.time_pt_text = "てん"
        self.time_pt_img = self.font.render(self.time_pt_text, True, self.color)

        # 残り球数
        self.ball = ball
        self.ball_text = "ぼーる:"
        self.ball_img = self.font.render(self.ball_text, True, self.color)
        self.ball_value_text = ""
        self.ball_value_img = self.font.render(self.ball_value_text, True, self.color)
        self.ball_pt_text = "てん"
        self.ball_pt_img = self.font.render(self.ball_pt_text, True, self.color)

        # パーフェクトボーナス
        self.perf_text = "ぼーなす:"
        self.perf_img = self.font.render(self.perf_text, True, self.color)
        self.perf_pt_text = "てん"
        self.perf_pt_img = self.font.render(self.perf_pt_text, True, self.color)

        # TOTAL
        self.total = 0
        self.total_font = pygame.font.Font(ORI_FONT, 75)
        self.total_text = "ごうけい:"
        self.total_img = self.total_font.render(self.total_text, True, (255, 0, 0))
        self.total_pt_text = "てん"
        self.total_pt_img = self.total_font.render(self.total_pt_text, True, (0, 0, 0))

        # スタンプ
        self.stamp_img = pygame.image.load(filename).convert_alpha()
        self.stamp_img_rect = self.end_img.get_rect()

        # 終わる
        self.gameend_text = "もどる"
        self.gameend_img = self.font.render(self.gameend_text, True, self.color)

        # コンテニュー
        self.continue_text = "もういっかい"
        self.continue_img = self.font.render(self.continue_text, True, self.color)

        # 選択管理
        self.choice = 0
        
        # …
        self.img = self.font.render("…", True, self.color)

        # 効果音
        self.sound1 = pygame.mixer.Sound("効果音/パッ.mp3")
        self.sound2 = pygame.mixer.Sound("効果音/ペタッ.mp3")
        self.sound3 = pygame.mixer.Sound("効果音/冷蔵庫を閉める.mp3")
        self.sound4 = pygame.mixer.Sound("効果音/カーソル移動1.mp3")
        self.sound5 = pygame.mixer.Sound("効果音/決定ボタンを押す26.mp3")
        self.sound6 = pygame.mixer.Sound("効果音/キャンセル6.mp3")
        self.sound7 = pygame.mixer.Sound("効果音/ホイッスル・連続.mp3")
        self.sound1.set_volume(1*SE_VOLUME/5)
        self.sound2.set_volume(1*SE_VOLUME/5)
        self.sound3.set_volume(1*SE_VOLUME/5)
        self.sound4.set_volume(1*SE_VOLUME/5)
        self.sound5.set_volume(1*SE_VOLUME/5)
        self.sound6.set_volume(1*SE_VOLUME/5)
        self.sound7.set_volume(1*SE_VOLUME/5)
        
        # 表示タイミング管理
        self.count = 330

    # 点数からスタンプ
    def evaluate(self, x1, x2, x3, x4):

        # 秀
        if self.total >= x1:
            self.stamp_img = pygame.image.load("block_game/j440_1_10.png").convert_alpha()
            self.stamp_img = pygame.transform.scale(self.stamp_img, (100, 100))
            self.stamp_img_rect = self.stamp_img.get_rect()

        # 優
        elif self.total >= x2:
            self.stamp_img = pygame.image.load("block_game/j440_1_11.png").convert_alpha()
            self.stamp_img = pygame.transform.scale(self.stamp_img, (100, 100))
            self.stamp_img_rect = self.stamp_img.get_rect()

        # 良
        elif self.total >= x3:
            self.stamp_img = pygame.image.load("block_game/j440_1_12.png").convert_alpha()
            self.stamp_img = pygame.transform.scale(self.stamp_img, (100, 100))
            self.stamp_img_rect = self.stamp_img.get_rect()

        # 可
        elif self.total >= x4:
            self.stamp_img = pygame.image.load("block_game/j440_1_13.png").convert_alpha()
            self.stamp_img = pygame.transform.scale(self.stamp_img, (100, 100))
            self.stamp_img_rect = self.stamp_img.get_rect()
            self.stamp_img.set_colorkey((255, 255, 255))

        # 不可
        else:
            self.stamp_img = pygame.image.load("block_game/j440_1_14.png").convert_alpha()
            self.stamp_img = pygame.transform.scale(self.stamp_img, (100, 100))
            self.stamp_img_rect = self.stamp_img.get_rect()
  
    def draw(self, screen):

        # 表示タイミング管理
        if self.count > 0:
            self.count -= 1

        # 終了表示
        screen.blit(self.image, self.rect.topleft)
        screen.blit(self.end_img, (SCREEN.centerx - self.end_font.size(self.end_text)[0]/2, SCREEN.top + 20))

        if self.count < 270:
            if self.count == 269:
                self.sound1.play()

            # 各項目とpt表示
            self.score_pt_img = self.font.render(self.score_pt_text, True, self.color)
            self.time_value_img = self.font.render(self.time_value_text, True, self.color)
            self.time_pt_img = self.font.render(self.time_pt_text, True, self.color)
            self.ball_value_img = self.font.render(self.ball_value_text, True, self.color)
            self.ball_pt_img = self.font.render(self.ball_pt_text, True, self.color)
            self.perf_pt_img = self.font.render(self.perf_pt_text, True, self.color)
            self.total_pt_img = self.total_font.render(self.total_pt_text, True, (255, 0, 0))
            self.gameend_img = self.font.render(self.gameend_text, True, (255, 255, 255*(1 - self.choice)))
            self.continue_img = self.font.render(self.continue_text, True, (255, 255, 255*self.choice))

            # スコア表示
            screen.blit(self.score_img, (FIELD.left + 5, FIELD.top))
            screen.blit(self.img, (FIELD.centerx + 30, FIELD.top))
            screen.blit(self.score_pt_img, (FIELD.right - self.font.size(self.score_pt_text)[0] - 5, FIELD.top))

            # 時間表示
            screen.blit(self.time_img, (FIELD.left + 5, FIELD.top + 70))
            screen.blit(self.time_value_img, (FIELD.centerx - 110, FIELD.top + 70))
            screen.blit(self.img, (FIELD.centerx + 30, FIELD.top + 70))
            screen.blit(self.time_pt_img, (FIELD.right - self.font.size(self.time_pt_text)[0] - 5, FIELD.top + 70))

            # 球数表示
            screen.blit(self.ball_img, (FIELD.left + 5, FIELD.top + 140))
            screen.blit(self.ball_value_img, (FIELD.centerx - 110, FIELD.top + 140))
            screen.blit(self.img, (FIELD.centerx + 30, FIELD.top + 140))
            screen.blit(self.ball_pt_img, (FIELD.right - self.font.size(self.ball_pt_text)[0] - 5, FIELD.top + 140))

            # パーフェクト表示
            screen.blit(self.perf_img, (FIELD.left + 5, FIELD.top + 210))
            screen.blit(self.img, (FIELD.centerx + 30, FIELD.top + 210))
            screen.blit(self.perf_pt_img, (FIELD.right - self.font.size(self.perf_pt_text)[0] - 5, FIELD.top + 210))

            # TOTAL表示
            screen.blit(self.total_img, (FIELD.left - 30, FIELD.bottom - 200))
            screen.blit(self.total_pt_img, (FIELD.right - self.total_font.size(self.total_pt_text)[0] + 30, FIELD.bottom - 200))
            
        if self.count < 255:
            if self.count == 254:
                self.sound1.play()

            # スコア点数表示
            self.score_pt_text = str(self.score.score).rjust(4) + "てん"
            
        if self.count < 240:
            if self.count == 239:
                self.sound1.play()

            # タイム点数表示
            if self.ball.num != 0:
                self.time_value_text = str(int(self.score.time/60/FRAMERATE)) + ":" + str(int(self.score.time/FRAMERATE)%60).zfill(2)
                self.time_pt_text = str(int(self.score.time/FRAMERATE)*10).rjust(4) + "てん"
            else:
                self.time_value_text = "-:--"
                self.time_pt_text = str(0).rjust(4) + "てん"

            
        if self.count < 225:
            if self.count == 224:
                self.sound1.play()

            # 球数点数表示
            self.ball_value_text = str(self.ball.num) + "こ"
            self.ball_pt_text = str(self.ball.num*500).rjust(4) + "てん"
            
        if self.count < 210:
            if self.count == 209:
                self.sound1.play()

            # パーフェクト点数表示
            self.pt = 0
            if bool(self.ball.blocks):
                self.pt = 0
            else:
                self.pt = 2000
            self.perf_pt_text = str(self.pt) + "てん"

        if self.count < 180:
            if self.count == 179:
                self.sound2.play()
            if self.count == 159:
                self.sound3.play()

            # TOTAL点数表示
            self.total = self.score.score + int(self.score.time/FRAMERATE)*10*(self.ball.num != 0) + self.ball.num*500 + self.pt
            self.total_pt_text = str(self.total) + "てん"

        if self.count < 150 and self.count >= 130:
            
            # スタンプ表示
            self.evaluate(6500, 5000, 2100, 900)
            self.stamp_img_rect.center = (FIELD.right - 5, FIELD.bottom - 230 + self.total_font.size(self.total_pt_text)[1])
            screen.blit(pygame.transform.rotozoom(self.stamp_img, - 15, max((self.count - 130)**2/200, 1)), (self.stamp_img_rect.topleft))

        if self.count < 130:
            
            # スタンプ表示
            self.evaluate(6500, 5000, 2100, 900)
            self.stamp_img_rect.center = (FIELD.right - 5, FIELD.bottom - 230 + self.total_font.size(self.total_pt_text)[1])
            screen.blit(pygame.transform.rotozoom(self.stamp_img, - 15, 1), (self.stamp_img_rect.topleft))

        if self.count < 100:

            # 選択肢表示
            screen.blit(self.gameend_img, (FIELD.right - self.font.size(self.gameend_text)[0] - 50, FIELD.bottom - 100))
            screen.blit(self.continue_img, (FIELD.left + 50 , FIELD.bottom - 100))

# 画面遷移のクラス
class Move_Page():

    # 初期化
    def __init__(self):
        self.image = pygame.Surface(SCREEN.size, flags=SRCALPHA)
        self.image.fill((0, 0, 0))
        self.image.set_alpha(255)
        self.rect = self.image.get_rect()
        self.rect.center = SCREEN.center
        self.draw = self.draw_no
        self.count = 0
        self.fin = 0
        self.next = 0

    # 最初
    def open(self, filename):
        self.count = 20
        self.image_file = filename
        self.draw = self.draw_open
        self.fin = 0
    
    # 最後
    def close(self, filename, next):
        self.count = 20
        self.image_file = filename

        # 遷移先を受け取る
        self.next = next
        self.draw = self.draw_close

    # 待機
    def draw_no(self, screen):
        self.image.fill((0, 0, 0))

    # 最初の映像
    def draw_open(self, screen):
        self.image = pygame.image.load(self.image_file + "/" + self.image_file + "_" + str(self.count) + ".png").convert_alpha()
        screen.blit(self.image, self.rect.topleft)
        if self.count == 0:
            self.draw = self.draw_no

        self.count -= 1

    # 最後の映像
    def draw_close(self, screen):
        self.image = pygame.image.load(self.image_file + "/" + self.image_file + "_" + str(20 - self.count) + ".png").convert_alpha()
        
        screen.blit(self.image, self.rect.topleft)
        if self.count == 0:

            # 終了
            self.fin = 1
            self.draw = self.draw_no

        self.count -= 1

# メインメニューのクラス
class Main():
    def __init__(self, face):
        self.black = (0, 0, 0)
        self.yellow = (255, 127, 0)
        self.face = face

        # はじめる
        self.start_text = "はじめる"
        self.start_font = pygame.font.Font(ORI_FONT, 56)
        self.start_img = self.start_font.render(self.start_text, True, self.black)
        self.start_num = 0

        # オプション
        self.option_text = "オプション"
        self.option_font = pygame.font.Font(ORI_FONT, 40)
        self.option_img = self.option_font.render(self.option_text, True, self.black)
        self.option_num = 0

        #終了
        self.end_font = pygame.font.Font(ORI_FONT, 40)
        self.end_text = "おわる"
        self.end_img = self.end_font.render(self.end_text, True, self.black)
        self.end_num = 0

        # はじめる紙
        self.start_paper = pygame.image.load("menu/start_paper.png")
        self.start_paper = pygame.transform.scale(self.start_paper, (323, 405))

        # おわる紙
        self.end_paper = pygame.image.load("menu/end_paper.png")
        self.end_paper = pygame.transform.scale(self.end_paper, (169, 100))

        # オプション紙
        self.option_paper = pygame.image.load("menu/option_paper.png")
        self.option_paper = pygame.transform.scale(self.option_paper, (276, 233))

        # 操作方法紙
        self.howt_paper = pygame.image.load("menu/howt.png")
        self.howt_paper = pygame.transform.scale(self.howt_paper, (416, 236))

        # 指名手配紙
        self.wanted_paper = pygame.image.load("menu/shimeitehai_frame.png")
        self.wanted_paper = pygame.transform.scale(self.wanted_paper, (210, 300))

        # 選択管理
        self.choice = -1

        # 効果音
        self.sound1 = pygame.mixer.Sound("効果音/カーソル移動1.mp3")
        self.sound2 = pygame.mixer.Sound("効果音/決定ボタンを押す26.mp3")
        self.sound3 = pygame.mixer.Sound("効果音/キャンセル6.mp3")
        self.sound1.set_volume(1*SE_VOLUME/5)
        self.sound2.set_volume(1*SE_VOLUME/5)
        self.sound3.set_volume(1*SE_VOLUME/5)

    def update(self):
        
        # それぞれ初期化
        self.start_img = self.start_font.render(self.start_text, True, self.black)
        self.option_img = self.option_font.render(self.option_text, True, self.black)
        self.end_img = self.end_font.render(self.end_text, True, self.black)

        # はじめる紙
        self.start_paper = pygame.image.load("menu/start_paper.png")
        self.start_paper = pygame.transform.scale(self.start_paper, (323, 405))

        # おわる紙
        self.end_paper = pygame.image.load("menu/end_paper.png")
        self.end_paper = pygame.transform.scale(self.end_paper, (169, 100))
        
        # オプション紙
        self.option_paper = pygame.image.load("menu/option_paper.png")
        self.option_paper = pygame.transform.scale(self.option_paper, (276, 233))

        # 操作方法紙
        self.howt_paper = pygame.image.load("menu/howt.png")
        self.howt_paper = pygame.transform.scale(self.howt_paper, (416, 236))

        # 指名手配紙
        self.wanted_paper = pygame.image.load("menu/shimeitehai_frame.png")
        self.wanted_paper = pygame.transform.scale(self.wanted_paper, (210, 300))
        
        # 選択によって画像の色と倍率を変化
        if self.choice == 0 or self.choice == 3:
            self.end_img = self.end_font.render(self.end_text, True, self.yellow)
            self.start_num = max(self.start_num - 1, 0)
            self.end_num = min(self.end_num + 1, 3)
            self.option_num = max(self.option_num - 1, 0)
        if self.choice == 1 or self.choice == 4:
            self.start_img = self.start_font.render(self.start_text, True, self.yellow)
            self.start_num = min(self.start_num + 1, 3)
            self.end_num = max(self.end_num - 1, 0)
            self.option_num = max(self.option_num - 1, 0)
        if self.choice == 2 or self.choice == 5:
            self.option_img = self.option_font.render(self.option_text, True, self.yellow)
            self.start_num = max(self.start_num - 1, 0)
            self.end_num = max(self.end_num - 1, 0)
            self.option_num = min(self.option_num + 1, 3)

        
        # 画像に文字を貼り付け
        self.start_paper.blit(self.start_img, (65, 100))
        self.option_paper.blit(self.option_img, (53, 56))
        self.end_paper.blit(self.end_img, (22, 37))

        # 顔の画像を作成
        self.face.image = pygame.transform.scale(self.face.image, (140,134))
        self.face.rect = self.face.image.get_rect()
        self.face.rect.center = (235, 416)

        # 倍率によって大きさ変化
        self.start_paper = pygame.transform.scale(self.start_paper, (323*(1 + self.start_num/30), 405*(1 + self.start_num/30)))
        self.end_paper = pygame.transform.scale(self.end_paper, (169*(1 + self.end_num/10), 100*(1 + self.end_num/10)))
        self.option_paper = pygame.transform.scale(self.option_paper, (276*(1 + self.option_num/20), 233*(1 + self.option_num/20)))


    def draw(self, screen):

        # screenに描画
        screen.blit(self.face.image, self.face.rect.topleft)
        screen.blit(self.start_paper, (400 + 161 - self.start_paper.get_width()/2, 150 + 202 - self.start_paper.get_height()/2))
        screen.blit(self.end_paper, (120 + 84 - self.end_paper.get_width()/2, 145 + 50 - self.end_paper.get_height()/2))
        screen.blit(self.howt_paper, (750, 135))
        screen.blit(self.option_paper, (800 + 138 - self.option_paper.get_width()/2, 360 + 116 - self.option_paper.get_height()/2))
        screen.blit(self.wanted_paper, (130, 280))

# タイトルのクラス
class Title():

    # 初期化
    def __init__(self, face):
        self.black = (0, 0, 0)
        self.img = pygame.image.load("title.png")
        self.img = pygame.transform.scale(self.img, (1059, 250))
        self.face = face
        self.title_text = "うなずいてスタート！"
        self.font = pygame.font.Font(ORI_FONT, 80)
        self.title_img = self.font.render(self.title_text, True, self.black)
        self.count = 0
        self.bgm = pygame.mixer.Sound("平日の午後.mp3")
        self.bgm.set_volume(0.4*BGM_VOLUME/5)
        self.sound = pygame.mixer.Sound("効果音/決定ボタンを押す26.mp3")
        self.bgm.set_volume(SE_VOLUME/5)
        self.bgm_wait = 15

    # 状態更新＆スクリーンに描画
    def draw(self, screen):
        self.face.image = pygame.transform.scale(self.face.image, (68,65))
        self.face.rect = self.face.image.get_rect()
        self.face.rect.center = (434, 506)
        self.title_img = self.font.render(self.title_text, True, (0, 0, 0, 0))
        self.count += 1
        self.count %= FRAMERATE
        self.title_img.set_alpha(255 - (self.count - 15)**2/FRAMERATE/FRAMERATE*255*4)
        screen.blit(self.face.image, self.face.rect.topleft)
        screen.blit(self.title_img, (SCREEN.centerx - self.font.size(self.title_text)[0]/2, 600))
        screen.blit(self.img, (SCREEN.centerx - self.img.get_width()/2, 40))

# オプションのクラス
class Option():

    # 初期化
    def __init__(self, face, bar, bars):
        self.black = (0, 0, 0)
        self.white = (255, 255, 255)
        self.face = face

        # オプション紙
        self.option_paper = pygame.image.load("cork_board_paper5.png")
        self.option_paper = pygame.transform.scale(self.option_paper, (947,900))

        # オプション
        self.option_text = "オプション"
        self.option_font = pygame.font.Font(ORI_FONT, 129)
        self.option_img = self.option_font.render(self.option_text, True, self.black)

        # もどる
        self.end_text = "もどる"
        self.end_font = pygame.font.Font(ORI_FONT, 80)
        self.end_img = self.end_font.render(self.end_text, True, self.black)

        self.papersize = [0, 0, 0, 0]
        self.status = -1

        # BGM調節
        self.bgm_paper = pygame.Surface((600, 100))
        self.bgm_paper.fill(self.white)
        self.bgm_font = pygame.font.Font(ORI_FONT, 40)
        self.bgm_img = self.bgm_font.render("おんがく", True, self.black)
        self.bgm_img_2 = self.bgm_font.render(":", True, self.black)
        self.bgmvol_img = self.bgm_font.render(str(BGM_VOLUME), True, self.black)

        # SE調節
        self.se_paper = pygame.Surface((600, 100))
        self.se_paper.fill(self.white)
        self.se_font = pygame.font.Font(ORI_FONT, 40)
        self.se_img = self.se_font.render("おと", True, self.black)
        self.se_img_2 = self.se_font.render(":", True, self.black)
        self.sevol_img = self.se_font.render(str(SE_VOLUME), True, self.black)

        # 顔
        self.face_paper = pygame.Surface((400, 120))
        self.face_paper.fill(self.white)
        
        # 拡声器画像
        self.kakuseiki = pygame.image.load("option/kakuseiki.png")
        self.kakuseiki = pygame.transform.scale(self.kakuseiki, (50, 50))
        self.kakuseiki = pygame.transform.flip(self.kakuseiki, 1, 0)
        self.mega_sound = pygame.image.load("option/mega_sound.png")
        self.mark_batsu = pygame.image.load("option/mark_batsu.png")
        self.mark_batsu = pygame.transform.scale(self.mark_batsu, (50, 50))

        # 音量画像
        self.white_sound = pygame.image.load("option/white_sound.png")
        self.white_sound = pygame.transform.scale(self.white_sound, (15,75))
        self.red_sound = pygame.image.load("option/red_sound.png")
        self.red_sound = pygame.transform.scale(self.red_sound, (15,75))
        self.yellow_sound = pygame.image.load("option/yellow_sound.png")
        self.yellow_sound = pygame.transform.scale(self.yellow_sound, (15,75))
        self.green_sound = pygame.image.load("option/green_sound.png")
        self.green_sound = pygame.transform.scale(self.green_sound, (15,75))
        self.blue_sound = pygame.image.load("option/blue_sound.png")
        self.blue_sound = pygame.transform.scale(self.blue_sound, (15,75))
        self.purple_sound = pygame.image.load("option/purple_sound.png")
        self.purple_sound = pygame.transform.scale(self.purple_sound, (15,75))

        self.check = [0, 0, 0, 0, 0, 0]
        self.fontsize = [40, 40, 40, 40, 40, 40]

        # 矢印画像
        self.bgm_larrow_font = pygame.font.Font(ORI_FONT, self.fontsize[0])
        self.bgm_rarrow_font = pygame.font.Font(ORI_FONT, self.fontsize[1])
        self.bgm_larrow = self.bgm_larrow_font.render("←", True, self.black)
        self.bgm_rarrow = self.bgm_rarrow_font.render("→", True, self.black)
        self.se_larrow_font = pygame.font.Font(ORI_FONT, self.fontsize[2])
        self.se_rarrow_font = pygame.font.Font(ORI_FONT, self.fontsize[3])
        self.se_larrow = self.se_larrow_font.render("←", True, self.black)
        self.se_rarrow = self.se_rarrow_font.render("→", True, self.black)
        self.face_larrow_font = pygame.font.Font(ORI_FONT, self.fontsize[4])
        self.face_rarrow_font = pygame.font.Font(ORI_FONT, self.fontsize[5])
        self.face_larrow = self.face_larrow_font.render("←", True, self.black)
        self.face_rarrow = self.face_rarrow_font.render("→", True, self.black)

        self.bars = bars
        self.bar = bar

        # 効果音
        self.sound1 = pygame.mixer.Sound("効果音/カーソル移動1.mp3")
        self.sound2 = pygame.mixer.Sound("効果音/決定ボタンを押す26.mp3")
        self.sound3 = pygame.mixer.Sound("効果音/キャンセル6.mp3")
        self.sound4 = pygame.mixer.Sound("効果音/移動不可.mp3")
        self.sound1.set_volume(1*SE_VOLUME/5)
        self.sound2.set_volume(1*SE_VOLUME/5)
        self.sound3.set_volume(1*SE_VOLUME/5)
        self.sound4.set_volume(1*SE_VOLUME/5)

    # フォントサイズ更新
    def fontsize_update(self):
        for i in range(6):
            if self.check[i] > 5:
                self.fontsize[i] = 51 - self.check[i]
                self.check[i] -= 1
            elif self.check[i] > 0:
                self.fontsize[i] = self.check[i] + 40
                self.check[i] -= 1

    # 紙サイズ更新
    def papersize_update(self):
        for i in range(4):
            if self.status == i:
                self.papersize[i] = min(self.papersize[i] + 2, 10)
            else:
                self.papersize[i] = max(self.papersize[i] - 2, 0)
    
    # BGM調節管理
    def make_bgm_paper(self):
        self.bgm_paper.fill(self.white)
        volume1 = self.white_sound
        volume2 = self.white_sound
        volume3 = self.white_sound
        volume4 = self.white_sound
        volume5 = self.white_sound
        if BGM_VOLUME == 0:
            self.bgm_paper.blit(self.mark_batsu, (240, 20))
        if BGM_VOLUME >= 1:
            self.bgm_paper.blit(pygame.transform.scale(self.mega_sound, (12, 20)), (240, 35))
            volume1 = self.purple_sound
        if BGM_VOLUME >= 2:
            volume2 = self.blue_sound
        if BGM_VOLUME >= 3:
            self.bgm_paper.blit(pygame.transform.scale(self.mega_sound, (18, 36)), (250, 27))
            volume3 = self.green_sound
        if BGM_VOLUME >= 4:
            volume4 = self.yellow_sound
        if BGM_VOLUME >= 5:
            self.bgm_paper.blit(pygame.transform.scale(self.mega_sound, (24, 60)), (265, 15))
            volume5 = self.red_sound
        volume = [volume1, volume2, volume3, volume4, volume5]
        if self.status == 0:
            self.bgm_img = self.bgm_font.render("おんがく", True, (255, 127, 0))
        else:
            self.bgm_img = self.bgm_font.render("おんがく", True, self.black)
        self.bgm_paper.blit(self.bgm_img, (0, 30))
        self.bgm_paper.blit(self.bgm_img_2, (160, 33))
        self.bgm_paper.blit(self.kakuseiki, (190,25))
        for i in range(5):
            self.bgm_paper.blit(volume[i], (300 + i*25, 12))
        self.bgm_paper.blit(self.bgmvol_img, (500, 30))
        self.bgm_paper.blit(self.bgm_larrow, (445 + 21 - self.bgm_larrow_font.size("←")[0]/2, 30 + 20 - self.bgm_larrow_font.size("←")[1]/2))
        self.bgm_paper.blit(self.bgm_rarrow, (546 + 21 - self.bgm_rarrow_font.size("←")[0]/2, 30 + 20 - self.bgm_rarrow_font.size("←")[1]/2))

    # SE調節管理
    def make_se_paper(self):
        self.se_paper.fill(self.white)
        volume1 = self.white_sound
        volume2 = self.white_sound
        volume3 = self.white_sound
        volume4 = self.white_sound
        volume5 = self.white_sound
        if SE_VOLUME == 0:
            self.se_paper.blit(self.mark_batsu, (240, 20))
        if SE_VOLUME >= 1:
            self.se_paper.blit(pygame.transform.scale(self.mega_sound, (12, 20)), (240, 35))
            volume1 = self.purple_sound
        if SE_VOLUME >= 2:
            volume2 = self.blue_sound
        if SE_VOLUME >= 3:
            self.se_paper.blit(pygame.transform.scale(self.mega_sound, (18, 36)), (250, 27))
            volume3 = self.green_sound
        if SE_VOLUME >= 4:
            volume4 = self.yellow_sound
        if SE_VOLUME >= 5:
            self.se_paper.blit(pygame.transform.scale(self.mega_sound, (24, 60)), (265, 15))
            volume5 = self.red_sound
        volume = [volume1, volume2, volume3, volume4, volume5]
        if self.status == 1:
            self.se_img = self.se_font.render("おと", True, (255, 127, 0))
        else:
            self.se_img = self.se_font.render("おと", True, self.black)
        self.se_paper.blit(self.se_img, (80, 30))
        self.se_paper.blit(self.se_img_2, (160, 33))
        self.se_paper.blit(self.kakuseiki, (190,25))
        for i in range(5):
            self.se_paper.blit(volume[i], (300 + i*25, 12))
        self.se_paper.blit(self.sevol_img, (500, 30))
        self.se_paper.blit(self.se_larrow, (445 + 21 - self.se_larrow_font.size("←")[0]/2, 30 + 20 - self.se_larrow_font.size("←")[1]/2))
        self.se_paper.blit(self.se_rarrow, (546 + 21 - self.se_rarrow_font.size("←")[0]/2, 30 + 20 - self.se_rarrow_font.size("←")[1]/2))

    # 顔着せ替え管理
    def make_face_paper(self):
        self.face_paper.fill(self.white)
        self.face_paper.blit(self.face.image, (self.face.rect.topleft))
        self.face_paper.blit(self.face_larrow, (70 + 21 - self.face_larrow_font.size("←")[0]/2, 60 - self.face_larrow_font.size("←")[1]/2))
        self.face_paper.blit(self.face_rarrow, (290 + 21 - self.face_rarrow_font.size("←")[0]/2, 60 - self.face_rarrow_font.size("←")[1]/2))
        self.bar.main_update()
        self.bars[BAR_INDEX].main_update()
        self.face_paper.blit(self.bar.image, (-self.face.image.get_width()/2 + self.bar.rect.left + self.face.image.get_width()*self.face.eye_x_rat, -self.face.image.get_height()/2 + self.bar.rect.top + self.face.image.get_height()*self.face.eye_y_rat))
        self.face_paper.blit(self.bars[BAR_INDEX].image, (-self.face.image.get_width()/2 + self.bars[BAR_INDEX].rect.left + self.face.image.get_width()*self.face.eye_x_rat, -self.face.image.get_height()/2 + self.bars[BAR_INDEX].rect.top + self.face.image.get_height()*self.face.eye_y_rat))
        
    # 画像更新
    def update(self):
        self.fontsize_update()
        self.papersize_update()
        self.face.image = pygame.transform.scale(self.face.image, (120,114))
        self.face.rect = self.face.image.get_rect()
        self.face.rect.center = (200, 60)
        self.sound1.set_volume(1*SE_VOLUME/5)
        self.sound2.set_volume(1*SE_VOLUME/5)
        self.sound3.set_volume(1*SE_VOLUME/5)
        self.sound4.set_volume(1*SE_VOLUME/5)
        self.option_paper = pygame.image.load("cork_board_paper5.png")
        self.option_paper = pygame.transform.scale(self.option_paper, (947,900))
        self.bgm_larrow_font = pygame.font.Font(ORI_FONT, self.fontsize[0])
        self.bgm_rarrow_font = pygame.font.Font(ORI_FONT, self.fontsize[1])
        self.bgm_larrow = self.bgm_larrow_font.render("←", True, self.black)
        self.bgm_rarrow = self.bgm_rarrow_font.render("→", True, self.black)
        self.se_larrow_font = pygame.font.Font(ORI_FONT, self.fontsize[2])
        self.se_rarrow_font = pygame.font.Font(ORI_FONT, self.fontsize[3])
        self.se_larrow = self.se_larrow_font.render("←", True, self.black)
        self.se_rarrow = self.se_rarrow_font.render("→", True, self.black)
        self.face_larrow_font = pygame.font.Font(ORI_FONT, self.fontsize[4])
        self.face_rarrow_font = pygame.font.Font(ORI_FONT, self.fontsize[5])
        self.face_larrow = self.face_larrow_font.render("←", True, self.black)
        self.face_rarrow = self.face_rarrow_font.render("→", True, self.black)
        self.bgmvol_img = self.bgm_font.render(str(BGM_VOLUME), True, self.black)
        self.sevol_img = self.se_font.render(str(SE_VOLUME), True, self.black)
        self.bgm_paper = pygame.transform.scale(self.bgm_paper, (600, 100))
        self.se_paper = pygame.transform.scale(self.se_paper, (600, 100))
        self.face_paper = pygame.transform.scale(self.face_paper, (400, 120))

    # スクリーンに描画
    def draw(self, screen):
        self.option_paper.blit(self.option_img, (201, 180))
        self.make_bgm_paper()
        self.make_se_paper()
        self.make_face_paper()
        self.bgm_paper = pygame.transform.scale(self.bgm_paper, (600*(1 + self.papersize[0]/100), 100*(1 + self.papersize[0]/100)))
        self.se_paper = pygame.transform.scale(self.se_paper, (600*(1 + self.papersize[1]/100), 100*(1 + self.papersize[1]/100)))
        self.face_paper = pygame.transform.scale(self.face_paper, (400*(1 + self.papersize[2]/100), 120*(1 + self.papersize[2]/100)))
        self.end_font = pygame.font.Font(ORI_FONT, 70 + self.papersize[3])
        if self.status == 3:
            self.end_img = self.end_font.render(self.end_text, True, (255, 127, 0))
        else:
            self.end_img = self.end_font.render(self.end_text, True, self.black)
        self.option_paper.blit(self.bgm_paper, (225 - self.papersize[0]*3, 380 - self.papersize[0]/2))
        self.option_paper.blit(self.se_paper, (225 - self.papersize[1]*3, 480 - self.papersize[1]/2))
        self.option_paper.blit(self.face_paper, (290 - self.papersize[2]*2, 590 - self.papersize[2]/2*1.2))
        self.option_paper.blit(self.end_img, (450 - self.end_font.size(self.end_text)[0]/2, 780 - self.end_font.size(self.end_text)[1]/2))
        screen.blit(self.option_paper, (SCREEN.centerx - self.option_paper.get_width()/1.8, -150))
        
# モードのクラス
class Mode():

    # 初期化
    def __init__(self, face):
        self.black = (0, 0, 0)
        self.white = (255, 255, 255)
        self.face = face

        # 描画用
        self.mode_paper = pygame.image.load("cork_board_paper1.png")
        self.mode_paper = pygame.transform.scale(self.mode_paper, (718,900))

        self.wanted = pygame.image.load("menu/shimeitehai_frame.png")
        self.wanted = pygame.transform.scale(self.wanted, (466, 666))

        self.end_paper = pygame.image.load("menu/end_paper.png")
        self.end_paper = pygame.transform.scale(self.end_paper, (375, 222))

        # テキスト
        self.mode_text = "はじめる"
        self.mode_font = pygame.font.Font(ORI_FONT, 124)
        self.mode_img = self.mode_font.render(self.mode_text, True, self.black)

        self.end_text = "もどる"
        self.end_font = pygame.font.Font(ORI_FONT, 30)
        self.end_img = self.end_font.render(self.end_text, True, self.black)
        
        self.easy_text = "かんたん"
        self.easy_font = pygame.font.Font(ORI_FONT, 40)
        self.easy_img = self.easy_font.render(self.easy_text, True, self.black)

        self.normal_text = "ふつう"
        self.normal_font = pygame.font.Font(ORI_FONT, 40)
        self.normal_img = self.normal_font.render(self.normal_text, True, self.black)
       
        self.diff_text = "むずかしい"
        self.diff_font = pygame.font.Font(ORI_FONT, 40)
        self.diff_img = self.diff_font.render(self.diff_text, True, self.black)

        self.bang_text = "？？？"
        self.bang_font = pygame.font.Font(ORI_FONT, 40)
        self.bang_img = self.bang_font.render(self.bang_text, True, self.black)

        self.high_text = "はいすこあ"
        self.high_font = pygame.font.Font(ORI_FONT, 35)
        self.high_img = self.high_font.render(self.high_text, True, self.black)

        self.score_text = "てん"
        self.score_font = pygame.font.Font(ORI_FONT, 30)
        self.score_img = self.score_font.render(self.score_text, True, self.black)

        self.stamp_img = pygame.image.load("block_game/j440_1_10.png").convert_alpha()
        self.stamp_img = pygame.transform.scale(self.stamp_img, (100, 100))

        self.fontsize = [40, 40, 40, 40, 40]
        self.fontcolor = [self.black, self.black, self.black, self.black, self.black]
        self.status = 0

        # 効果音
        self.sound1 = pygame.mixer.Sound("効果音/カーソル移動1.mp3")
        self.sound2 = pygame.mixer.Sound("効果音/決定ボタンを押す26.mp3")
        self.sound3 = pygame.mixer.Sound("効果音/キャンセル6.mp3")
        self.sound1.set_volume(1*SE_VOLUME/5)
        self.sound2.set_volume(1*SE_VOLUME/5)
        self.sound3.set_volume(1*SE_VOLUME/5)

    # 文字サイズ更新
    def font_update(self):
        for i in range(5):
            if i == self.status%5:
                self.fontsize[i] = min(self.fontsize[i] + 1, 45)
                self.fontcolor[i] = (255, 127, 0)
            else:
                self.fontsize[i] = max(self.fontsize[i] - 1, 40)
                self.fontcolor[i] = self.black

    # 点数からスタンプ
    def evaluate(self, x1, x2, x3, x4, score):

        # 秀
        if score >= x1:
            self.stamp_img = pygame.image.load("block_game/j440_1_10.png").convert_alpha()
            self.stamp_img = pygame.transform.scale(self.stamp_img, (70, 70))
            self.stamp_img_rect = self.stamp_img.get_rect()

        # 優
        elif score >= x2:
            self.stamp_img = pygame.image.load("block_game/j440_1_11.png").convert_alpha()
            self.stamp_img = pygame.transform.scale(self.stamp_img, (70, 70))
            self.stamp_img_rect = self.stamp_img.get_rect()

        # 良
        elif score >= x3:
            self.stamp_img = pygame.image.load("block_game/j440_1_12.png").convert_alpha()
            self.stamp_img = pygame.transform.scale(self.stamp_img, (70, 70))
            self.stamp_img_rect = self.stamp_img.get_rect()

        # 可
        elif score >= x4:
            self.stamp_img = pygame.image.load("block_game/j440_1_13.png").convert_alpha()
            self.stamp_img = pygame.transform.scale(self.stamp_img, (70, 70))
            self.stamp_img_rect = self.stamp_img.get_rect()
            self.stamp_img.set_colorkey((255, 255, 255))

        # 不可
        else:
            self.stamp_img = pygame.image.load("block_game/j440_1_14.png").convert_alpha()
            self.stamp_img = pygame.transform.scale(self.stamp_img, (70, 70))
            self.stamp_img_rect = self.stamp_img.get_rect()

    # 状態更新
    def update(self):
        self.mode_paper = pygame.image.load("cork_board_paper1.png")
        self.mode_paper = pygame.transform.scale(self.mode_paper, (718,900))
        self.font_update()
        self.evaluate(6500, 5000, 2100, 900, high_score[self.status%5])
        if high_score[self.status%5] == -1:
            self.score_text = "--てん"
        else:
            self.score_text = str(high_score[self.status%5]) + "てん"
        self.score_img = self.score_font.render(self.score_text, True, self.black)
        
        # 文字更新
        self.easy_font = pygame.font.Font(ORI_FONT, self.fontsize[0])
        self.easy_img = self.easy_font.render(self.easy_text, True, self.fontcolor[0])
        self.normal_font = pygame.font.Font(ORI_FONT, self.fontsize[1])
        self.normal_img = self.normal_font.render(self.normal_text, True, self.fontcolor[1])
        self.diff_font = pygame.font.Font(ORI_FONT, self.fontsize[2])
        self.diff_img = self.diff_font.render(self.diff_text, True, self.fontcolor[2])
        self.bang_font = pygame.font.Font(ORI_FONT, self.fontsize[3])
        self.bang_img = self.bang_font.render(self.bang_text, True, self.fontcolor[3])
        self.end_font = pygame.font.Font(ORI_FONT, self.fontsize[4] - 10)
        self.end_img = self.end_font.render(self.end_text, True, self.fontcolor[4])

        # 顔画像更新
        self.face.image = pygame.transform.scale(self.face.image, (311, 297))
        self.face.rect = self.face.image.get_rect()
        self.face.rect.center = (71, 434)

        # 紙に描画
        self.mode_paper.blit(self.mode_img, (144, 222))
        self.mode_paper.blit(self.end_img, (450 + 45 - self.end_font.size(self.end_text)[0]/2, 780 + 16 - self.end_font.size(self.end_text)[1]/2))
        self.mode_paper.blit(self.easy_img, (170 + 81 - self.easy_font.size(self.easy_text)[0]/2, 420 + 22 - self.easy_font.size(self.easy_text)[1]/2))
        self.mode_paper.blit(self.normal_img, (170 + 60 - self.normal_font.size(self.normal_text)[0]/2, 510 + 21 - self.normal_font.size(self.normal_text)[1]/2))
        self.mode_paper.blit(self.diff_img, (170 + 103 - self.diff_font.size(self.diff_text)[0]/2, 600 + 24 - self.diff_font.size(self.diff_text)[1]/2))
        self.mode_paper.blit(self.bang_img, (170 + 60 - self.bang_font.size(self.bang_text)[0]/2, 690 +21 - self.bang_font.size(self.bang_text)[1]/2))
        if high_score[self.status%5] != -1 and self.status%5 != 4:
            self.mode_paper.blit(self.stamp_img, (450, 520))
        if self.status%5 != 4:
            self.mode_paper.blit(self.high_img, (420, 420))
            self.mode_paper.blit(self.score_img, (600 - self.score_font.size(self.score_text)[0], 470))
            
        
    # スクリーンに描画
    def draw(self, screen):
        screen.blit(self.face.image, self.face.rect.topleft)
        screen.blit(self.mode_paper, (SCREEN.centerx - 230, -170))
        screen.blit(self.wanted, (-160, 130))
        screen.blit(self.end_paper, (-150, -160))



# ブロック崩しゲーム本体       
def block_game(bar_w, balls, block_cols, block_rows, block_w, block_h, speed, level):

    # スクリーン作成
    screen_block = pygame.image.load("block_game/renga.png")
    screen_block = pygame.transform.scale(screen_block, SCREEN.size)
    field = pygame.image.load("block_game/sky.jpg")
    field = pygame.transform.scale(field, FIELD.size)

    # 描画用グループ作成
    gp = pygame.sprite.Group()

    # 衝突判定用グループ作成
    blocks = pygame.sprite.Group()
    
    # 顔を作成
    face = Face()
    
    # スコアを作成
    score = Score()
    
    # バーを作成
    global BAR_WIDTH, BAR_HEIGHT
    BAR_WIDTH = bar_w
    BAR_HEIGHT = 20
    bar = Bar("bar.png", face)
    gp.add(bar)
    if BAR_INDEX == 1:
        BAR_WIDTH = 100
    if BAR_INDEX == 2:
        BAR_WIDTH = 100
        BAR_HEIGHT = 50
    bar2 = Bar(bar_list[BAR_INDEX], face)

    # ボールを作成
    global BALL_SPEED
    BALL_SPEED = speed
    ball = Ball("block_game/ball.png", bar, blocks, face, score, balls, level)
    gp.add(ball)
    
    # ブロックの配列を作成
    global BLOCK_ROWS, BLOCK_COLS, BLOCK_WIDTH, BLOCK_HEIGHT
    BLOCK_COLS = block_cols
    BLOCK_ROWS = block_rows
    BLOCK_WIDTH = block_w
    BLOCK_HEIGHT = block_h
    for row in range(BLOCK_ROWS):
        for col in range(BLOCK_COLS):
            block = Block("block_game/block2.png", col, row)
            gp.add(block)
            blocks.add(block)
            
    #画像を作成
    idou_img = pygame.image.load("block_game/idou.png")
    idou_img = pygame.transform.scale(idou_img, (265, 196))
    kettei_img = pygame.image.load("block_game/kettei.png")
    kettei_img = pygame.transform.scale(kettei_img, (155, 196))
    cat_img = pygame.image.load("block_game/yukuefumei_pet_cat.png")
    cat_img = pygame.transform.scale(cat_img, (250, 315))
            
    # リザルトを作成
    result = Result("block_game/end.png", score, ball)

    #画面遷移を作成
    move_page = Move_Page()
    move_page.open("move_circle")

    # BGMストップ
    MAIN_BGM.stop()

    running = True

    # ゲームスタート
    with mp_face_detection.FaceDetection(
        model_selection=0, min_detection_confidence=0.5) as face_detection:
      while cap.isOpened():

        # カメラ画像取得
        success, image = cap.read()
        if not success:
            print("Ignoring empty camera frame.")
            continue
    
        # 顔検出
        image.flags.writeable = False
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        face_results = face_detection.process(image)
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        # 検出した値で更新
        if face_results.detections:
            max_det = face_results.detections[0] 
            max_x = max_det.location_data.relative_bounding_box.width
            for detection in face_results.detections:
                if detection.location_data.relative_bounding_box.width > max_x:
                    max_det = detection
                    max_x = detection.location_data.relative_bounding_box.width

            face.update(image, max_det)
    
        # ゲーム内エンティティの更新
        gp.update()
        
        # ゲーム画面の更新
        screen.blit(screen_block, SCREEN.topleft)
        screen.blit(field, (FIELD.left, FIELD.top))
        screen.blit(face.image, (face.rect.centerx - face.eye_x, face.rect.centery - face.eye_y))
        gp.draw(screen)
        score.draw(screen)
        bar2.main_update()
        screen.blit(bar2.image, (bar2.rect.left, bar2.rect.top))
        screen.blit(idou_img, (977, 200))
        screen.blit(kettei_img, (1030, 430))
        screen.blit(cat_img, (10, 270))

        # 終了条件
        if ball.num == 0 or score.timeup or not(bool(blocks)):

            # ボールをグループから削除
            if gp.has(ball):
                gp.remove(ball)
                score.update()
                score.bgm.stop()
                result.sound7.play()
            
            # リザルト表示
            result.draw(screen)

            # 状態と入力に応じて状態を変化
            if face.key == LEFT and face.prekey == NONE and result.count < 100 and result.count >= 0:
                result.choice = 0
                result.sound4.play()
            if face.key == RIGHT and face.prekey == NONE and result.count < 100 and result.count >= 0:
                result.choice = 1
                result.sound4.play()
            if face.key == A_BUTTON and result.count > 30:
                result.count = 30
            elif face.key == A_BUTTON and result.count == 0:
                move_page.close("move_circle", result.choice)
                result.count = -1
                if result.choice == 0:
                    result.sound5.play()
                elif result.choice == 1:
                    result.sound6.play()
        else:
            score.update()

        # 画面遷移の表示
        move_page.draw(screen)

        pygame.display.flip()
        t = clock.tick(30)
        
        # キー入力&強制終了
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
                move_page.next = 1
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
                #if event.key == pygame.K_SPACE:
                #    face.key = A_BUTTON
                #if event.key == pygame.K_RIGHT:
                #    face.key = RIGHT
                #if event.key == pygame.K_LEFT:
                #    face.key = LEFT

        # 終了
        if move_page.fin == 1:
            running = False
        if running == False:
            break

    # ハイスコア更新
    high_score[level - 1] = max(high_score[level - 1], result.total)
        
    # 次の遷移先を確定
    if move_page.next == 0:
        return MODE + level
    elif move_page.next == 1:
        return MAINMENU

# メインメニュー
def main_menu():

    # スクリーン作成
    screen_block = pygame.image.load("menu/menu_back.png")
    screen_block = pygame.transform.scale(screen_block, SCREEN.size)

    # 描画用グループ作成
    gp = pygame.sprite.Group()

    # 顔を作成
    face = Face()

    # バーを作成
    global BAR_WIDTH, BAR_HEIGHT
    BAR_WIDTH = 130
    BAR_HEIGHT = 24
    bar = Bar("bar.png", face)
    if BAR_INDEX == 2:
        BAR_HEIGHT = 65
    bar2 = Bar(bar_list[BAR_INDEX], face)

    # 表示用インスタンスを作成
    main = Main(face)

    # 画面遷移を作成
    move_page = Move_Page()
    move_page.open("move_circle")

    # bgmの音量・タイミングを管理
    MAIN_BGM.set_volume(0.4*BGM_VOLUME/5)
    bgm_wait = 15

    running = True

    # ゲームスタート
    with mp_face_detection.FaceDetection(
        model_selection=0, min_detection_confidence=0.5) as face_detection:
      while cap.isOpened():
  
        # カメラ画像取得
        success, image = cap.read()
        if not success:
            print("Ignoring empty camera frame.")
            continue

        # 顔検出
        image.flags.writeable = False
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        face_results = face_detection.process(image)
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        # 検出した値で更新
        if face_results.detections:
            max_det = face_results.detections[0] 
            max_x = max_det.location_data.relative_bounding_box.width
            for detection in face_results.detections:
                if detection.location_data.relative_bounding_box.width > max_x:
                    max_det = detection
                    max_x = detection.location_data.relative_bounding_box.width

            face.update(image, max_det)

        # キー入力&強制終了
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    move_page.next = 1
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
                #if event.key == pygame.K_SPACE:
                #    face.key = A_BUTTON
                #if event.key == pygame.K_RIGHT:
                #    face.key = RIGHT
                #if event.key == pygame.K_LEFT:
                #    face.key = LEFT

        # ゲーム内エンティティの更新
        gp.update()
        main.update()

        # 曲をスタート
        if MAIN_BGM.get_num_channels() == 0 and bgm_wait == 0:
            MAIN_BGM.play()
        bgm_wait = max(bgm_wait - 1, 0)

        # 入力から選択を更新
        if face.key == LEFT and face.prekey == NONE and main.choice < 3 and bgm_wait == 0:
            main.choice -= 1
            main.choice %= 3
            main.sound1.play()
        if face.key == RIGHT and face.prekey == NONE and main.choice < 3 and bgm_wait == 0:
            main.choice += 1
            main.choice %= 3
            main.sound1.play()

        # 入力から次のページへ
        if face.key == A_BUTTON and main.choice == 0:
            move_page.close("move_circle", 0)
            main.sound3.play()
            main.choice = 3
        if face.key == A_BUTTON and main.choice == 1:
            move_page.close("move_circle", 1)
            main.sound2.play()
            main.choice = 4
        if face.key == A_BUTTON and main.choice == 2:
            move_page.close("move_circle", 2)
            main.sound2.play()
            main.choice = 5
        
        
        # ゲーム画面の更新
        screen.blit(screen_block, SCREEN.topleft)
        main.draw(screen)
        bar.main_update()
        bar2.main_update()
        screen.blit(bar.image, (-70 + bar.rect.left + 140*face.eye_x_rat, -68 + bar.rect.top + 134*face.eye_y_rat))
        screen.blit(bar2.image, (-70 + bar2.rect.left + 140*face.eye_x_rat, -68 + bar2.rect.top + 134*face.eye_y_rat))
        screen.blit(main.wanted_paper, (130, 280))
        gp.draw(screen)
        
        # 画面遷移の表示
        move_page.draw(screen)

        pygame.display.flip()
        t = clock.tick(30)
        
        # 終了
        if move_page.fin == 1:
            running = False      
        if running == False:
            break
    
    # 次の遷移先を確定
    if move_page.next == 0:
        return TITLE
    elif move_page.next == 1:
        return MODE
    elif move_page.next == 2:
        return OPTION

# タイトル
def title():

    # スクリーン作成
    screen_block = pygame.image.load("menu/title.png")
    screen_block = pygame.transform.scale(screen_block, SCREEN.size)

    # 描画用グループ作成
    gp = pygame.sprite.Group()

    # 顔を作成
    face = Face()

    # バーを作成
    global BAR_WIDTH, BAR_HEIGHT
    BAR_WIDTH = 60
    BAR_HEIGHT = 12
    bar = Bar("bar.png", face)
    if BAR_INDEX == 2:
        BAR_HEIGHT = 30
    bar2 = Bar(bar_list[BAR_INDEX], face)

    # 画面遷移を作成
    move_page = Move_Page()
    move_page.open("move_circle")

    # タイトルを作成
    title = Title(face)

    # BGM
    MAIN_BGM.stop()
    
    running = True

    # ゲームスタート
    with mp_face_detection.FaceDetection(
        model_selection=0, min_detection_confidence=0.5) as face_detection:
      while cap.isOpened():
  
        # カメラ画像取得
        success, image = cap.read()
        if not success:
            print("Ignoring empty camera frame.")
            continue

        # 顔検出
        image.flags.writeable = False
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        face_results = face_detection.process(image)
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        # 検出した値で更新
        if face_results.detections:
            max_det = face_results.detections[0] 
            max_x = max_det.location_data.relative_bounding_box.width
            for detection in face_results.detections:
                if detection.location_data.relative_bounding_box.width > max_x:
                    max_det = detection
                    max_x = detection.location_data.relative_bounding_box.width

            face.update(image, max_det)

        # キー入力&強制終了
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    move_page.next = 1
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
                #if event.key == pygame.K_SPACE:
                #    face.key = A_BUTTON
                #if event.key == pygame.K_RIGHT:
                #    face.key = RIGHT
                #if event.key == pygame.K_LEFT:
                #    face.key = LEFT

        # ゲーム内エンティティの更新
        gp.update()

        # BGM
        if title.bgm.get_num_channels() == 0 and title.bgm_wait == 0:
            title.bgm.play(-1)

        title.bgm_wait = max(title.bgm_wait - 1, 0)

        # ゲーム画面の更新
        screen.blit(screen_block, SCREEN.topleft)
        gp.draw(screen)
        title.draw(screen)
        bar.main_update()
        bar2.main_update()
        screen.blit(bar.image, (-34 + bar.rect.left + 68*face.eye_x_rat, -32 + bar.rect.top + 65*face.eye_y_rat))
        screen.blit(bar2.image, (-34 + bar2.rect.left + 68*face.eye_x_rat, -32 + bar2.rect.top + 65*face.eye_y_rat))

        # 次のページへ
        if face.key == A_BUTTON:
            title.sound.play()
            move_page.close("move_circle", 1)

        # 画面遷移表示
        move_page.draw(screen)

        pygame.display.flip()
        t = clock.tick(30)
        
        # 終了
        if move_page.fin == 1:
            running = False      
        if running == False:
            break

    # BGMストップ
    title.bgm.stop()    
    
    # 画面遷移先の決定
    if move_page.next == 0:
        return END_GAME
    elif move_page.next == 1:
        return MAINMENU
    elif move_page.next == 2:
        return END_GAME

# オプション
def option():

    # スクリーン作成
    screen_block = pygame.image.load("board.png")
    screen_block = pygame.transform.scale(screen_block, SCREEN.size)

    global BGM_VOLUME, SE_VOLUME

    # 描画用グループ作成
    gp = pygame.sprite.Group()

    # 顔を作成
    face = Face()

    # バーを作成
    global BAR_WIDTH, BAR_HEIGHT, BAR_INDEX
    BAR_WIDTH = 115
    BAR_HEIGHT = 22
    bar = Bar("bar.png", face)
    bar2_0 = Bar(bar_list[0], face)
    bar2_1 = Bar(bar_list[1], face)
    BAR_HEIGHT = 57
    bar2_2 = Bar(bar_list[2], face)
    bars = [bar2_0, bar2_1, bar2_2]

    # 画面遷移を作成
    move_page = Move_Page()
    move_page.open("move_circle")

    # オプションを作成
    option = Option(face, bar, bars)

    running = True

    # ゲームスタート
    with mp_face_detection.FaceDetection(
        model_selection=0, min_detection_confidence=0.5) as face_detection:
      while cap.isOpened():
  
        # カメラ画像取得
        success, image = cap.read()
        if not success:
            print("Ignoring empty camera frame.")
            continue

        # 顔検出
        image.flags.writeable = False
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        face_results = face_detection.process(image)
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        # 検出した値で更新
        if face_results.detections:
            max_det = face_results.detections[0] 
            max_x = max_det.location_data.relative_bounding_box.width
            for detection in face_results.detections:
                if detection.location_data.relative_bounding_box.width > max_x:
                    max_det = detection
                    max_x = detection.location_data.relative_bounding_box.width

            face.update(image, max_det)

        # キー入力&強制終了
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    move_page.next = 1
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
                #if event.key == pygame.K_SPACE:
                #    face.key = A_BUTTON
                #if event.key == pygame.K_RIGHT:
                #    face.key = RIGHT
                #if event.key == pygame.K_LEFT:
                #    face.key = LEFT

        # ゲーム内エンティティの更新
        gp.update()
        option.update()

        # BGMスタート
        if MAIN_BGM.get_num_channels() == 0:
            MAIN_BGM.play()
        MAIN_BGM.set_volume(0.4*BGM_VOLUME/5)

        # 入力から状態更新

        # BGM調整に移動
        if face.key == A_BUTTON and face.prekey == NONE and option.status == -1:
            option.status = 0
            option.sound1.play()

        # BGM調整
        elif face.key == LEFT and face.prekey == NONE and option.status == 0:
            if BGM_VOLUME == 0:
                option.sound4.play()
            else:
                option.sound1.play()
            BGM_VOLUME = max(BGM_VOLUME - 1, 0)
            option.check[0] = 10
        elif face.key == RIGHT and face.prekey == NONE and option.status == 0:
            if BGM_VOLUME == 5:
                option.sound4.play()
            else:
                option.sound1.play()
            BGM_VOLUME = min(BGM_VOLUME + 1, 5)
            option.check[1] = 10

        # SE調整に移動
        elif face.key == A_BUTTON and face.prekey == NONE and option.status == 0:
            option.sound1.play()
            option.status = 1

        # SE調整
        elif face.key == LEFT and face.prekey == NONE and option.status == 1:
            if SE_VOLUME == 0:
                option.sound4.play()
            else:
                option.sound1.play()
            SE_VOLUME = max(SE_VOLUME - 1, 0)
            option.check[2] = 10
        elif face.key == RIGHT and face.prekey == NONE and option.status == 1:
            if SE_VOLUME == 5:
                option.sound4.play()
            else:
                option.sound1.play()
            SE_VOLUME = min(SE_VOLUME + 1, 5)
            option.check[3] = 10

        # 顔の着せ替えに移動
        elif face.key == A_BUTTON and face.prekey == NONE and option.status == 1:
            option.sound1.play()
            option.status = 2

        # 顔の着せ替え
        elif face.key == LEFT and face.prekey == NONE and option.status == 2:
            BAR_INDEX -= 1
            BAR_INDEX %= 3
            option.sound1.play()
            option.check[4] = 10
        elif face.key == RIGHT and face.prekey == NONE and option.status == 2:
            BAR_INDEX += 1
            BAR_INDEX %= 3
            option.sound1.play()
            option.check[5] = 10

        # もどるに移動
        elif face.key == A_BUTTON and face.prekey == NONE and option.status == 2:
            option.sound1.play()
            option.status = 3

        # 終了
        elif face.key == A_BUTTON and face.prekey == NONE and option.status == 3:
            option.sound3.play()
            move_page.close("move_circle", 0)

        # ゲーム画面の更新
        screen.blit(screen_block, SCREEN.topleft)
        gp.draw(screen)
        option.draw(screen)
        
        # BGMスタート
        if MAIN_BGM.get_num_channels() == 0:
            MAIN_BGM.play()

        # 画面遷移表示
        move_page.draw(screen)

        pygame.display.flip()
        t = clock.tick(30)
        

        # 終了
        if move_page.fin == 1:
            running = False      
        if running == False:
            break

    # 画面遷移先の決定
    if move_page.next == 0:
        return MAINMENU
    else:
        return END_GAME

# モード
def mode():

    # スクリーン作成
    screen_block = pygame.image.load("board.png")
    screen_block = pygame.transform.scale(screen_block, SCREEN.size)

    # 描画用グループ作成
    gp = pygame.sprite.Group()

    # 顔を作成
    face = Face()

    # バーを作成
    global BAR_WIDTH, BAR_HEIGHT
    BAR_WIDTH = 289
    BAR_HEIGHT = 53
    bar = Bar("bar.png", face)
    if BAR_INDEX == 2:
        BAR_HEIGHT = 144
    bar2 = Bar(bar_list[BAR_INDEX], face)

    # 画面遷移を作成
    move_page = Move_Page()
    move_page.open("move_circle")

    # modeを作成
    mode = Mode(face)

    running = True

    # ゲームスタート
    with mp_face_detection.FaceDetection(
        model_selection=0, min_detection_confidence=0.5) as face_detection:
      while cap.isOpened():

        # カメラ画像取得
        success, image = cap.read()
        if not success:
            print("Ignoring empty camera frame.")
            continue

        # 顔検出
        image.flags.writeable = False
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        face_results = face_detection.process(image)
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        # 検出した値で更新
        if face_results.detections:
            max_det = face_results.detections[0] 
            max_x = max_det.location_data.relative_bounding_box.width
            for detection in face_results.detections:
                if detection.location_data.relative_bounding_box.width > max_x:
                    max_det = detection
                    max_x = detection.location_data.relative_bounding_box.width

            face.update(image, max_det)

        # キー入力&強制終了
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    move_page.next = 1
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
                #if event.key == pygame.K_SPACE:
                #    face.key = A_BUTTON
                #if event.key == pygame.K_RIGHT:
                #    face.key = RIGHT
                #if event.key == pygame.K_LEFT:
                #    face.key = LEFT

        # ゲーム内エンティティの更新
        gp.update()
        mode.update()

        # 入力から選択を更新
        if face.key == LEFT and face.prekey == NONE and mode.status < 5:
            mode.status -= 1
            mode.status %= 5
            mode.sound1.play()
        if face.key == RIGHT and face.prekey == NONE and mode.status < 5:
            mode.status += 1
            mode.status %= 5
            mode.sound1.play()

        # 入力から次のページへ
        if face.key == A_BUTTON and mode.status < 5:
            move_page.close("move_circle", mode.status)
            if mode.status == 4:
                mode.sound3.play()
            else:
                mode.sound2.play()
            mode.status += 5
        
        # ゲーム画面の更新
        screen.blit(screen_block, SCREEN.topleft)
        gp.draw(screen)
        mode.draw(screen)
        bar.main_update()
        bar2.main_update()
        screen.blit(bar.image, (-face.image.get_width()/2 + bar.rect.left + face.image.get_width()*face.eye_x_rat, -face.image.get_height()/2 + bar.rect.top + face.image.get_height()*face.eye_y_rat))
        screen.blit(bar2.image, (-face.image.get_width()/2 + bar2.rect.left + face.image.get_width()*face.eye_x_rat, -face.image.get_height()/2 + bar2.rect.top + face.image.get_height()*face.eye_y_rat))
        screen.blit(mode.wanted, (-160, 130))

        # 画面遷移表示
        move_page.draw(screen)

        # BGMスタート
        if MAIN_BGM.get_num_channels() == 0:
            MAIN_BGM.play()

        pygame.display.flip()
        t = clock.tick(30)
        
        # 終了
        if move_page.fin == 1:
            running = False      
        if running == False:
            break

    # 画面遷移先の決定
    if move_page.next == 0:
        return BLOCK_GAME_EASY
    elif move_page.next == 1:
        return BLOCK_GAME_NORMAL
    elif move_page.next == 2:
        return BLOCK_GAME_HARD
    elif move_page.next == 3:
        return MODE
    else:
        return MAINMENU
    
# メイン関数
def main():

    # 初期画面
    page_index = TITLE
    
    # 各画面の関数を画面番号に応じて実行
    while(1):
        if page_index == TITLE:
            page_index = title()
        elif page_index == MAINMENU:
            page_index = main_menu()
        elif page_index == MODE:
            page_index = mode()
        elif page_index == BLOCK_GAME_EASY:
            page_index = block_game(200, 3, 5, 2, 120, 50, 5, 1)
        elif page_index == BLOCK_GAME_NORMAL:
            page_index = block_game(200, 3, 6, 4, 100, 40, 5, 2)
        elif page_index == BLOCK_GAME_HARD:
            page_index = block_game(100, 2, 10, 5, 60, 25, 7, 3)
        elif page_index == OPTION:
            page_index = option()
        
        elif page_index == END_GAME:
            break
        
    print("end")

if __name__ == "__main__":
    main()