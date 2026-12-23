// tools/build_rooms.py 가 만듦 — 손으로 고치지 말 것. 주인공 집 1 · 2층 + 포켓몬센터 안 (칸 · 옮겨 가는 칸 · 살펴볼 곳 · 사람 그림 자리).
//   사람: px py = 방 그림 안 자리 (그 자리에 그대로 그림) · sx w h = rooms-npcs.png 안 · tile = 서 있는 칸 (발 아래). 대사 = city.js
export const ROOMS = {
 "home1In": {
  "name": "주인공의 집 1층",
  "kind": "room",
  "zone": null,
  "art": "home1",
  "indoor": true,
  "rows": [
   "XXXXXXXXXXXX",
   "XXXXXXXXXXXX",
   "XXXXXX....XX",
   "...........X",
   "...XXX.....X",
   "....XX.....X",
   "...XXXX....X",
   "....XXX....X",
   "...........X",
   "X..XXXXXXXXX"
  ],
  "warps": {
   "8,2": "up",
   "9,2": "up",
   "1,9": "out",
   "2,9": "out"
  },
  "doors": {},
  "signs": {
   "1,2": "fridge",
   "2,2": "sink",
   "3,2": "stove",
   "4,2": "cupboard",
   "5,2": "cupboard",
   "3,4": "shelf",
   "4,4": "shelf",
   "5,4": "tv1",
   "5,5": "tv1",
   "4,6": "table",
   "5,6": "table",
   "4,7": "table",
   "5,7": "table"
  },
  "pts": {
   "entry": [
    1,
    8
   ],
   "stairs": [
    8,
    3
   ]
  },
  "npcs": [
   {
    "px": 47,
    "py": 80,
    "w": 11,
    "h": 14,
    "tile": [
     3,
     5
    ],
    "id": "sister",
    "sx": 0
   },
   {
    "px": 45,
    "py": 106,
    "w": 14,
    "h": 20,
    "tile": [
     3,
     7
    ],
    "id": "mom",
    "sx": 12
   }
  ]
 },
 "home2In": {
  "name": "주인공의 집 2층",
  "kind": "room",
  "zone": null,
  "art": "home2",
  "indoor": true,
  "rows": [
   "XXXXXXXXXXX",
   "XXXXXXXXXXX",
   "....XXX.XXX",
   ".........XX",
   "........XXX",
   "........XXX",
   "........XXX",
   "..........X",
   "..........X"
  ],
  "warps": {
   "1,2": "down",
   "2,2": "down"
  },
  "doors": {},
  "signs": {
   "3,1": "clock",
   "4,2": "tv2",
   "5,2": "tv2",
   "6,2": "console",
   "7,1": "picture",
   "8,2": "pc",
   "9,2": "pc",
   "9,3": "chair",
   "8,4": "bed",
   "9,4": "bed",
   "8,5": "bed",
   "9,5": "bed",
   "8,6": "bed",
   "9,6": "bed"
  },
  "pts": {
   "stairs": [
    2,
    3
   ]
  },
  "npcs": []
 },
 "centerIn": {
  "name": "포켓몬센터",
  "kind": "room",
  "zone": null,
  "art": "center",
  "indoor": true,
  "rows": [
   "XXXXXXXXXXXXXXX",
   "XXXXXXXXXXXXXXX",
   "XXXXXXXXXXXXXXX",
   "X....XXX.XX...X",
   "X.XX.XXXXXX....",
   "XXX............",
   "XXX............",
   "XXX.........XX.",
   "X..........XXX.",
   "XXXXXXX..XXXXXX"
  ],
  "warps": {
   "7,9": "out",
   "8,9": "out"
  },
  "doors": {
   "1,5": "escalator",
   "2,5": "escalator",
   "1,6": "escalator",
   "2,6": "escalator",
   "1,7": "escalator",
   "2,7": "escalator",
   "7,4": "nurse",
   "8,4": "nurse",
   "9,4": "nurse"
  },
  "signs": {
   "1,2": "plant",
   "3,2": "books",
   "4,2": "books",
   "11,2": "pcbox",
   "12,2": "map",
   "13,2": "map",
   "2,4": "cushion",
   "3,4": "cushion",
   "11,8": "cushion",
   "12,9": "cushion",
   "13,9": "cushion",
   "12,7": "glass",
   "13,7": "glass",
   "12,8": "glass",
   "13,8": "glass",
   "5,4": "counter",
   "6,4": "counter",
   "10,4": "counter"
  },
  "pts": {
   "entry": [
    7,
    8
   ],
   "nurse": [
    8,
    5
   ]
  },
  "npcs": [
   {
    "px": 122,
    "py": 34,
    "w": 19,
    "h": 19,
    "tile": [
     8,
     3
    ],
    "id": "nurse",
    "sx": 27
   },
   {
    "px": 14,
    "py": 58,
    "w": 12,
    "h": 21,
    "tile": [
     1,
     4
    ],
    "id": "cgramps",
    "sx": 47
   },
   {
    "px": 204,
    "py": 38,
    "w": 16,
    "h": 17,
    "tile": [
     13,
     3
    ],
    "id": "cbald",
    "sx": 60
   },
   {
    "px": 206,
    "py": 83,
    "w": 12,
    "h": 20,
    "tile": [
     13,
     6
    ],
    "id": "cgreen",
    "sx": 77
   },
   {
    "px": 174,
    "py": 105,
    "w": 12,
    "h": 12,
    "tile": [
     11,
     7
    ],
    "id": "cgirl",
    "sx": 90
   }
  ]
 }
};
