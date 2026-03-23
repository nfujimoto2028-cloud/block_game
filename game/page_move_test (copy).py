import cv2
import mediapipe as mp
mp_face_detection = mp.solutions.face_detection
mp_drawing = mp.solutions.drawing_utils
import math
import pygame
from pygame.locals import *
import pygame.mixer
import sys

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
BAR_RANGE_HEIGHT = BALL_RADIUS + 15

# ボリューム
BGM_VOLUME = 5
SE_VOLUME = 5

# ゲーム画面の作成
screen = pygame.display.set_mode(SCREEN.size)
#field = pygame.image.load("sky.jpg")
#field = pygame.transform.scale(field, FIELD.size)
#field = pygame.Surface(FIELD.size)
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
MAINMENU = 2
BLOCK_GAME = 3
TITLE = 1
OPTION = 4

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
        if max(self.lands[4][1], self.lands[5][1]) < min(self.lands[0][1], self.lands[1][1]):
            self.key = A_BUTTON
        elif self.angle > 15:
            self.key = LEFT
        elif self.angle < -15:
            self.key = RIGHT
        else:
            self.key = NONE
            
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
        self.timex = SCREEN.right - 50 - self.font.size("0:00")[0]
        self.timey = SCREEN.top + 50
        self.timeup = False
        self.image = pygame.Surface(SCREEN.size)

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

    # スコア、時間、３，２，１，Startを表示
    def draw(self, screen):
        score_img = self.font.render("すこあ:" + str(self.score), True, (0, 0, 0))
        screen.blit(score_img, (self.scorex, self.scorey))
        if self.time > 180*FRAMERATE:
            time_img = self.font.render(str(int(180*FRAMERATE/60/FRAMERATE)) + ":" + str(int(180*FRAMERATE/FRAMERATE)%60).zfill(2), True, (0, 0, 0))
        else:
            time_img = self.font.render(str(int(self.time/60/FRAMERATE)) + ":" + str(int(self.time/FRAMERATE)%60).zfill(2), True, (0, 0, 0))
        screen.blit(time_img, (self.timex, self.timey))

        if self.time < 183*FRAMERATE and self.time >= 182*FRAMERATE:
            self.image = pygame.image.load("block_game/three.png").convert_alpha()
            self.image = pygame.transform.scale(self.image, (167, 200)) #(792, 947)
            self.image, self.h = self.get_img(self.time - 182*FRAMERATE)
            self.rect = self.image.get_rect()
            self.rect.center = SCREEN.center
            screen.blit(self.image, (self.rect.left, self.rect.top + self.h))
            if self.time % FRAMERATE == 29:
                self.numsound.play()

        if self.time < 182*FRAMERATE and self.time >= 181*FRAMERATE:
            self.image = pygame.image.load("block_game/two.png").convert_alpha()
            self.image = pygame.transform.scale(self.image, (162, 200)) #(792, 976)
            self.image, self.h = self.get_img(self.time - 181*FRAMERATE)
            self.rect = self.image.get_rect()
            self.rect.center = SCREEN.center
            screen.blit(self.image, (self.rect.left, self.rect.top + self.h))
            if self.time % FRAMERATE == 29:
                self.numsound.play()
            
        if self.time < 181*FRAMERATE and self.time >= 180*FRAMERATE:
            self.image = pygame.image.load("block_game/one.png").convert_alpha()
            self.image = pygame.transform.scale(self.image, (123, 200)) #(585,950)
            self.image, self.h = self.get_img(self.time - 180*FRAMERATE)
            self.rect = self.image.get_rect()
            self.rect.center = SCREEN.center
            screen.blit(self.image, (self.rect.left, self.rect.top + self.h))
            if self.time % FRAMERATE == 29:
                self.numsound.play()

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
        
    # 位置・角度の更新
    def update(self):
        self.angle = self.face.angle
        self.image = pygame.transform.rotate(self.image_const, self.angle)
        
        if self.face.angle < -20:
            self.x = self.x + 10
        elif self.face.angle < -10:
            self.x = self.x + 5
        elif self.face.angle > 20:
            self.x = self.x - 10
        elif self.face.angle > 10:
            self.x = self.x - 5
            
        if self.x < FIELD.left + self.width/2:
            self.x = FIELD.left + self.width/2    
        if self.x > FIELD.right - self.width/2:
            self.x = FIELD.right - self.width/2
            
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
    def __init__(self, filename, bar, blocks, face, score, num):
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
            self.rotate(self.bar.angle)
            self.dy = -self.dy
            self.rotate(-self.bar.angle)
            self.count = 10
            self.hit_bar.play()
            
        # 連続衝突回避
        self.count = max(self.count - 1, 0)
        
        # ボールを落としたとき
        if self.rect.top > FIELD.bottom:
            #self.dy = -self.dy
            self.num -= 1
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
                
                self.score.score += 10
          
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
        
# 待機状態のボールのクラス
class Waiting_Ball(pygame.sprite.Sprite):
    # 初期化
    def __init__(self, filename, ball, num):
        pygame.sprite.Sprite.__init__(self)
        self.rad = BALL_RADIUS
        self.image = pygame.image.load(filename).convert_alpha()
        self.image = pygame.transform.scale(self.image, (2*self.rad,2*self.rad))
        self.rect = self.image.get_rect()
        self.ball = ball
        self.count = 0
        if num == 1:
            self.update = self.wait1
        if num == 2:
            self.update = self.wait2
            
    def wait2(self):
        self.rect.center = ((SCREEN.right + FIELD.right)/2, SCREEN.bottom - 118)
        if self.ball.rect.top > FIELD.bottom:
            self.count = 6
            self.update = self.wait2_1
            
    def wait2_1(self):
        self.rect.center = ((SCREEN.right + FIELD.right)/2, SCREEN.bottom - 112 + (6 - self.count)**2/2)
        self.count -= 1
        if self.count == 0:
            self.update = self.wait1
        
    def wait1(self):
        self.rect.center = ((SCREEN.right + FIELD.right)/2, SCREEN.bottom - 100)
        if self.ball.rect.top > FIELD.bottom:
            self.update = self.end
            
    def end(self):
        self.rect.center = (SCREEN.right + 100, SCREEN.bottom + 100)
              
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

    def evaluate(self, x1, x2, x3, x4):
        if self.total >= x1:
            self.stamp_img = pygame.image.load("block_game/j440_1_10.png").convert_alpha()
            self.stamp_img = pygame.transform.scale(self.stamp_img, (100, 100))
            self.stamp_img_rect = self.stamp_img.get_rect()

        elif self.total >= x2:
            self.stamp_img = pygame.image.load("block_game/j440_1_11.png").convert_alpha()
            self.stamp_img = pygame.transform.scale(self.stamp_img, (100, 100))
            self.stamp_img_rect = self.stamp_img.get_rect()

        elif self.total >= x3:
            self.stamp_img = pygame.image.load("block_game/j440_1_12.png").convert_alpha()
            self.stamp_img = pygame.transform.scale(self.stamp_img, (100, 100))
            self.stamp_img_rect = self.stamp_img.get_rect()

        elif self.total >= x4:
            self.stamp_img = pygame.image.load("block_game/j440_1_13.png").convert_alpha()
            self.stamp_img = pygame.transform.scale(self.stamp_img, (100, 100))
            self.stamp_img_rect = self.stamp_img.get_rect()
            self.stamp_img.set_colorkey((255, 255, 255))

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

            # スコア
            screen.blit(self.score_img, (FIELD.left + 5, FIELD.top))
            screen.blit(self.img, (FIELD.centerx + 70, FIELD.top))
            screen.blit(self.score_pt_img, (FIELD.right - self.font.size(self.score_pt_text)[0] - 5, FIELD.top))
            # 時間
            screen.blit(self.time_img, (FIELD.left + 5, FIELD.top + 70))
            screen.blit(self.time_value_img, (FIELD.centerx - 70, FIELD.top + 70))
            screen.blit(self.img, (FIELD.centerx + 70, FIELD.top + 70))
            screen.blit(self.time_pt_img, (FIELD.right - self.font.size(self.time_pt_text)[0] - 5, FIELD.top + 70))
            # 球数
            screen.blit(self.ball_img, (FIELD.left + 5, FIELD.top + 140))
            screen.blit(self.ball_value_img, (FIELD.centerx - 70, FIELD.top + 140))
            screen.blit(self.img, (FIELD.centerx + 70, FIELD.top + 140))
            screen.blit(self.ball_pt_img, (FIELD.right - self.font.size(self.ball_pt_text)[0] - 5, FIELD.top + 140))
            # パーフェクト
            screen.blit(self.perf_img, (FIELD.left + 5, FIELD.top + 210))
            screen.blit(self.img, (FIELD.centerx + 70, FIELD.top + 210))
            screen.blit(self.perf_pt_img, (FIELD.right - self.font.size(self.perf_pt_text)[0] - 5, FIELD.top + 210))
            # TOTAL
            screen.blit(self.total_img, (FIELD.left + 5, FIELD.bottom - 200))
            screen.blit(self.total_pt_img, (FIELD.right - self.total_font.size(self.total_pt_text)[0] - 5, FIELD.bottom - 200))
            
        if self.count < 255:
            if self.count == 254:
                self.sound1.play()
            # スコア表示
            self.score_pt_text = str(self.score.score).rjust(4) + "てん"
            
        if self.count < 240:
            if self.count == 239:
                self.sound1.play()
            # タイム表示
            self.time_value_text = str(int(self.score.time/60/FRAMERATE)) + ":" + str(int(self.score.time/FRAMERATE)%60).zfill(2)
            self.time_pt_text = str(int(self.score.time/FRAMERATE)).rjust(4) + "てん"
            
        if self.count < 225:
            if self.count == 224:
                self.sound1.play()
            # 球数表示
            self.ball_value_text = str(self.ball.num) + "こ"
            self.ball_pt_text = str(self.ball.num*100).rjust(4) + "てん"
            
        if self.count < 210:
            if self.count == 209:
                self.sound1.play()
            # パーフェクト表示
            self.pt = 0
            if bool(self.ball.blocks):
                self.pt = 0
            else:
                self.pt = 1000
            self.perf_pt_text = str(self.pt) + "てん"

        if self.count < 180:
            if self.count == 179:
                self.sound2.play()
            if self.count == 159:
                self.sound3.play()
            # TOTAL表示
            self.total = self.score.score + int(self.score.time/FRAMERATE) + self.ball.num*100 + self.pt
            self.total_pt_text = str(self.total) + "てん"

        if self.count < 150 and self.count >= 130:
            
            # スタンプ表示
            self.evaluate(1800, 1500, 300, 100)
            self.stamp_img_rect.center = (FIELD.right - 5, FIELD.bottom - 230 + self.total_font.size(self.total_pt_text)[1])
            #self.stamp_img.set_alpha(max(10*(self.count - 140), 250))
            screen.blit(pygame.transform.rotozoom(self.stamp_img, - 15, max((self.count - 130)**2/200, 1)), (self.stamp_img_rect.topleft))

        if self.count < 130:
            
            # スタンプ表示
            self.evaluate(1800, 1500, 300, 100)
            self.stamp_img_rect.center = (FIELD.right - 5, FIELD.bottom - 230 + self.total_font.size(self.total_pt_text)[1])
            #self.stamp_img.set_alpha(max(10*(self.count - 140), 250))
            screen.blit(pygame.transform.rotozoom(self.stamp_img, - 15, 1), (self.stamp_img_rect.topleft))

        if self.count < 100:
            # 選択表示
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
        #self.subimage = pygame.image.load("ball.png")
        #self.subimage = pygame.transform.scale(self.subimage, (max(0, (15 - self.count)*100),max(0, (15 - self.count)*100)))
        #self.subrect = self.subimage.get_rect()
        #self.subrect.center = SCREEN.center
        #self.image.blit(self.subimage, self.subrect.topleft)
        #for x in range(SCREEN.width):
        #    for y in range(SCREEN.height):
        #        r, g, b, a = self.image.get_at((x, y))
        #        # アルファチャンネルがある程度の値以上の場合は黒にする（シルエット）
        #        if r == 0 and g == 0 and b == 0:
        #            self.image.set_at((x, y), (0, 0, 0, 255))
        #        else:
        #            self.image.set_at((x, y), (0, 0, 0, 0))

        #pygame.image.save(self.image, "move_circle/move_circle_" + str(self.count) + ".png")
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
        # 終わる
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
    def __init__(self, face):
        #self.title_img = pygame.image.load("")
        self.face = face

    def draw(self, screen):
        self.face.image = pygame.transform.scale(self.face.image, (68,65))
        self.face.rect = self.face.image.get_rect()
        self.face.rect.center = (434, 506)

        screen.blit(self.face.image, self.face.rect.topleft)

# オプションのクラス
class Option():
    def __init__(self, face):
        self.face = face

    def draw(self, screen):
        self.face.image = pygame.transform.scale(self.face.image, (68,65))
        self.face.rect = self.face.image.get_rect()
        self.face.rect.center = (434, 506)

        screen.blit(self.face.image, self.face.rect.topleft)

# ブロック崩しゲーム本体       
def block_game():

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
    BAR_WIDTH = 200
    BAR_HEIGHT = 20
    bar = Bar("bar.png", face)
    gp.add(bar)

    # ボールを作成
    ball = Ball("block_game/ball.png", bar, blocks, face, score, 3)
    gp.add(ball)

    # ボールの待機列を作成
    waiting_ball1 = Waiting_Ball("block_game/ball.png", ball, 1)
    waiting_ball2 = Waiting_Ball("block_game/ball.png", ball, 2)
    gp.add(waiting_ball1)
    gp.add(waiting_ball2)

    # ブロックの配列を作成
    for row in range(BLOCK_ROWS):
        for col in range(BLOCK_COLS):
            block = Block("block_game/block2.png", col, row)
            gp.add(block)
            blocks.add(block)
            
            
            
    # リザルトを作成
    result = Result("block_game/end.png", score, ball)

    #画面遷移を作成
    move_page = Move_Page()
    move_page.open("move_circle")

    

    running = True

    # ゲームスタート
    with mp_face_detection.FaceDetection(
        model_selection=0, min_detection_confidence=0.5) as face_detection:
      while cap.isOpened():
  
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
            for detection in face_results.detections:
                face.update(image, detection)
                
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
                if event.key == pygame.K_SPACE:
                    face.key = A_BUTTON
                if event.key == pygame.K_RIGHT:
                    face.key = RIGHT
                if event.key == pygame.K_LEFT:
                    face.key = LEFT
    

        

        # ゲーム内エンティティの更新
        gp.update()
        
    
        # ゲーム画面の更新
        screen.blit(screen_block, SCREEN.topleft)
        screen.blit(field, (FIELD.left, FIELD.top))
        screen.blit(face.image, (face.rect.centerx - face.eye_x, face.rect.centery - face.eye_y))
        gp.draw(screen)
        score.draw(screen)

        
        # 終了条件
        if ball.num == 0 or score.timeup or not(bool(blocks)):
            # ボールをグループから削除
            if gp.has(ball):
                gp.remove(ball)
                score.bgm.stop()
                result.sound7.play()
                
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


        # ゲーム開始時の映像
        move_page.draw(screen)


    
        pygame.display.flip()
        t = clock.tick(30)
        #print(t)
        
        # 終了
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    move_page.next = 1
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
        
        if move_page.fin == 1:
            running = False      
        
        if running == False:
            
            break

    # 次の遷移先を確定
    if move_page.next == 0:
        return BLOCK_GAME
    elif move_page.next == 1:
        return MAINMENU

# メインメニュー
def main_menu():
    screen_block = pygame.image.load("menu/menu_back.png")
    screen_block = pygame.transform.scale(screen_block, SCREEN.size)

    # 描画用グループ作成
    gp = pygame.sprite.Group()

    # 顔を作成
    face = Face()

    # バーを作成
    global BAR_WIDTH, BAR_HEIGHT
    BAR_WIDTH = 130
    BAR_HEIGHT = 20
    bar = Bar("bar.png", face)

    # 表示用インスタンスを作成
    main = Main(face)

    # 画面遷移を作成
    move_page = Move_Page()
    move_page.open("move_circle")

    running = True

    # ゲームスタート
    with mp_face_detection.FaceDetection(
        model_selection=0, min_detection_confidence=0.5) as face_detection:
      while cap.isOpened():
  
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
            for detection in face_results.detections:
                face.update(image, detection)

        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
                if event.key == pygame.K_SPACE:
                    face.key = A_BUTTON
                if event.key == pygame.K_RIGHT:
                    face.key = RIGHT
                if event.key == pygame.K_LEFT:
                    face.key = LEFT

        # ゲーム内エンティティの更新
        gp.update()
        main.update()

        # 入力から選択を更新
        if face.key == LEFT and face.prekey == NONE and main.choice < 3:
            main.choice -= 1
            main.choice %= 3
            main.sound1.play()
        if face.key == RIGHT and face.prekey == NONE and main.choice < 3:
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
        screen.blit(bar.image, (-70 + bar.rect.left + 140*face.eye_x_rat, -68 + bar.rect.top + 134*face.eye_y_rat))
        screen.blit(main.wanted_paper, (130, 280))
        gp.draw(screen)
        
        # ゲーム開始時の映像
        move_page.draw(screen)

        pygame.display.flip()
        t = clock.tick(30)

        # 終了
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.event.post(pygame.event.Event(pygame.QUIT))

        if move_page.fin == 1:
            running = False      
        
        if running == False:
            
            break
    
    # 次の遷移先を確定
    if move_page.next == 0:
        return TITLE
    elif move_page.next == 1:
        return BLOCK_GAME
    elif move_page.next == 2:
        return END_GAME

# タイトル
def title():
    screen_block = pygame.image.load("menu/title.png")
    screen_block = pygame.transform.scale(screen_block, SCREEN.size)

    # 描画用グループ作成
    gp = pygame.sprite.Group()

    # 顔を作成
    face = Face()

    # バーを作成
    global BAR_WIDTH, BAR_HEIGHT
    BAR_WIDTH = 60
    BAR_HEIGHT = 10
    bar = Bar("bar.png", face)

    # 画面遷移を作成
    move_page = Move_Page()
    move_page.open("move_circle")

    # タイトルを作成
    title = Title(face)

    running = True

    # ゲームスタート
    with mp_face_detection.FaceDetection(
        model_selection=0, min_detection_confidence=0.5) as face_detection:
      while cap.isOpened():
  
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
            for detection in face_results.detections:
                face.update(image, detection)

        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
                if event.key == pygame.K_SPACE:
                    face.key = A_BUTTON
                if event.key == pygame.K_RIGHT:
                    face.key = RIGHT
                if event.key == pygame.K_LEFT:
                    face.key = LEFT

        # ゲーム内エンティティの更新
        gp.update()

        # ゲーム画面の更新
        screen.blit(screen_block, SCREEN.topleft)
        gp.draw(screen)
        title.draw(screen)
        bar.main_update()
        screen.blit(bar.image, (-34 + bar.rect.left + 68*face.eye_x_rat, -32 + bar.rect.top + 65*face.eye_y_rat))

        if face.key == A_BUTTON:
            move_page.close("move_circle", 1)


        # ゲーム開始時の映像
        move_page.draw(screen)

        pygame.display.flip()
        t = clock.tick(30)

        # 終了
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.event.post(pygame.event.Event(pygame.QUIT))

        if move_page.fin == 1:
            running = False      
        
        if running == False:
            
            break

    if move_page.next == 0:
        return END_GAME
    elif move_page.next == 1:
        return MAINMENU
    elif move_page.next == 2:
        return END_GAME

def option():
    screen_block = pygame.image.load("menu/title.png")
    screen_block = pygame.transform.scale(screen_block, SCREEN.size)

    # 描画用グループ作成
    gp = pygame.sprite.Group()

    # 顔を作成
    face = Face()

    # バーを作成
    global BAR_WIDTH, BAR_HEIGHT
    BAR_WIDTH = 60
    BAR_HEIGHT = 10
    bar = Bar("bar.png", face)

    # 画面遷移を作成
    move_page = Move_Page()
    move_page.open("move_circle")

    # オプションを作成
    option = Option(face)

    running = True

    # ゲームスタート
    with mp_face_detection.FaceDetection(
        model_selection=0, min_detection_confidence=0.5) as face_detection:
      while cap.isOpened():
  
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
            for detection in face_results.detections:
                face.update(image, detection)

        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
                if event.key == pygame.K_SPACE:
                    face.key = A_BUTTON
                if event.key == pygame.K_RIGHT:
                    face.key = RIGHT
                if event.key == pygame.K_LEFT:
                    face.key = LEFT

        # ゲーム内エンティティの更新
        gp.update()

        # ゲーム画面の更新
        screen.blit(screen_block, SCREEN.topleft)
        gp.draw(screen)
        option.draw(screen)
        bar.main_update()
        screen.blit(bar.image, (-34 + bar.rect.left + 68*face.eye_x_rat, -32 + bar.rect.top + 65*face.eye_y_rat))

        # ゲーム開始時の映像
        move_page.draw(screen)

        pygame.display.flip()
        t = clock.tick(30)

        # 終了
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.event.post(pygame.event.Event(pygame.QUIT))

        if move_page.fin == 1:
            running = False      
        
        if running == False:
            
            break

    if move_page.next == 0:
        return END_GAME
    elif move_page.next == 1:
        return MAINMENU
    elif move_page.next == 2:
        return END_GAME



def main():
    page_index = 4
    
    while(1):
        if page_index == MAINMENU:
            page_index = main_menu()
        elif page_index == BLOCK_GAME:
            page_index = block_game()
        elif page_index == TITLE:
            page_index = title()
        elif page_index == OPTION:
            page_index = option()

        elif page_index == END_GAME:
            break
        print(page_index)
        
    print("end")

if __name__ == "__main__":
    main()
