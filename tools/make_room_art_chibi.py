#!/usr/bin/env python3
"""NOAH Daily 1.11.0 — 쿼터뷰 방 배경 9종 치비 셀 애니 스타일 변환.

기존 v1.8.0 픽셀 방 배경(1024×960, 같은 쿼터뷰 구도·창문·러그·단차 돌출부)을 `images --edit`의 베이스로 써서
같은 레이아웃·같은 카메라·같은 창문 위치를 그대로 유지한 채 픽셀 디더만 걷어낸 부드러운 파스텔 셀 애니 방
일러스트 9종을 만들었습니다(원본 생성 PNG는 저장소 밖 `work/v1110-art/raw/rooms/bg_*_edit.png`).

  · 구도·좌표계: ROOM_GEOM(320×300 room unit ↔ 1024×960 = 3.2배) 그대로 — 벽 모서리·바닥 마름모·러그 중심·
    왼쪽 창문 위치가 기존 픽셀 방과 같은 자리(격자 오버레이 대조 완료)
  · 팔레트: 배경별 톤(아늑한 방·벚꽃·별밤·숲·바닷가 일몰·크리스마스·여름 바다·가을 단풍·카페) 유지
  · 형식: 1024×960 RGB WebP lossy q90 (무손실은 9종 약 4.5MB → q90 0.7MB)

실행: python3 tools/make_room_art_chibi.py [--src /workspace/work/v1110-art/raw/rooms] [--out assets/rooms] [--q 90]
"""
import argparse
import glob
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYS = ['bg_room', 'bg_blossom', 'bg_night', 'bg_forest', 'bg_beach', 'bg_xmas', 'bg_sea', 'bg_autumn', 'bg_cafe']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default='/workspace/work/v1110-art/raw/rooms')
    ap.add_argument('--out', default=os.path.join(ROOT, 'assets', 'rooms'))
    ap.add_argument('--q', type=int, default=90)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    total = 0.0
    for k in KEYS:
        p = os.path.join(args.src, k + '_edit.png')
        im = Image.open(p).convert('RGB')
        if im.size != (1024, 960):
            im = im.resize((1024, 960), Image.LANCZOS)
        out = os.path.join(args.out, k + '.webp')
        if args.q >= 100:
            im.save(out, 'WEBP', lossless=True, quality=100, method=4)
        else:
            im.save(out, 'WEBP', quality=args.q, method=6)
        kb = os.path.getsize(out) / 1024
        total += kb
        print('%s 1024×960  %.1fKB' % (k, kb))
    print('방 배경 %d종 → %s (합계 %.1fKB)' % (len(KEYS), args.out, total))


if __name__ == '__main__':
    main()
