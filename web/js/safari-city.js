// tools/build_city.py 가 만듦 — 손으로 고치지 말 것. 합스 시티 지도 (칸 · 문 · 표지판 · 자리 이름). 대사 · 사람 = safari-city-data.js
export const CITY = {
 "cityHarbor": {
  "name": "합스 시티 · 항구 마을",
  "kind": "city",
  "zone": null,
  "art": "cityHarbor",
  "rows": [
   "TTTTTTTTTTTTTTTT.ppp.TTTTTTTTTTTTTT~~~~~",
   "TTTTTTTTTTTTTTTT.ppp.TTTTTTTTTTTTTT~~rr~",
   "TTTTTTTTTTTTTTTT.ppp.TTTTTTTTTTTTTT~~rr~",
   "TTTTTTTTTTTTTTTT.ppp......TTTTTTTTT~~~~~",
   "TTTTTTTTTTTTTTT..ppp......TTTTTTTTT~~~~~",
   "~TTTTTTTTTTTT....pppXXXXX.TTTTTTTTT~rr~~",
   "~TTT.............pppXXXXX........TT~rr~~",
   "~TTTFFF.......FFFppp....XXXXXXXX.TT~~~~~",
   "~TTTF...XXXXX....ppp....XXXXXXXX.TT~~~~~",
   "~~..F..bXXXXXb...ppp....XXXXXXXX~~~~~~~~",
   "~~..F..bXXXXXb...ppp....XXXXXXXX~rr~~~~~",
   "~~..F..bXXDXXb...ppp...SXXXDXXXX~~~~~~~~",
   "rr..F..Sppppppppppppppppppppppp....~~~~~",
   "~~..F...ppppppppppppppppppppppp....~~~~~",
   "~~......ppppppppppppppppppppppp.........",
   "~~.XXXXX.ppp.....ppp...~~~~~~~~~~~~~~~~~",
   "~~.XXXXX.ppp.....pppXXXXX~~~~~~~~~~rr~~~",
   "rr.XXDXXSppp.....pppXXXXX~~~~~~~~~~rr~~~",
   "~~.......ppp.....pppXXDXX~~~~~~~~rr~~~~~",
   "~~F.pppppppppppppppp...~~~~~~~~~~~~~~~~~",
   "~FF.pppppppppppppppp...~~ppppppppppppp~~",
   "~........ppp...S.ppp...~~ppppppppppppp~~",
   "~.XXXXXX.ppp.....ppp...~~pp.........pprr",
   "~.XXXXXX.pppXXXXXppp...~~pp.XXXXXXX.pp~~",
   "~.XXXXXX.pppXXXXXppp...~~ppbXXXXXXXbpp~~",
   "~.XXDXXXSpppXDXXXppp...~~ppbXXXXXXXbpp~~",
   "~..pppppppppppppppppppppppS.XXXDXXX.pp~~",
   "~..pppppppppppppppppppppppp...ppp...pp~~",
   "~......ppppp.....ppp.....ppppppppppppprr",
   "~......ppppp...f.ppp.....ppppppppppppp~~",
   "~......opppo....fppp..Fpppppppppp~~~~~~~",
   "~.FFFFFpppppFFFf.ppp..Fpppppppppp~~~~~~~",
   "~.FpppppppppppF.fppp..Fpppppppppppppppp~",
   "~.FpppppppppppFf.ppp..FpXXXXXXXXXpppppp~",
   "~.FpooppppopppF.fpppXXXpXXXXXXXXXpp~~~~~",
   "~.FpppoppppoppFf.pppXXXpXXXXXXXXXpp~~~~~",
   "~.FppoppppopopF.fppp...pXXXXXXXXXpp~~~~~",
   "~.FpppppppppppFf.ppp...pXXXXXXXXXpp~~~~~",
   "~.FpppppppppppF.fppp...SXXXDXXXXXpp~~~~~",
   "~.FpppppppppppFf.pppppppppppppppppppp~~~",
   "~.FXXXXXpXXXXXF.fpppppppppppppppppppp~~~",
   "~.FXXXXXpXXXXXFf.pppXXXXXXXXXXppppppp~rr",
   "~.FpppppppppppF.fpppXXXXXXXXXXppppppp~~~",
   "~.FpppppppppppFf.pppXDXXXXXXXXppppppp~~~",
   "~.FXXXXXpXXXXXF.fpppppppppppppppppppp~~~",
   "~.FXXXXXpXXXXXFf.pppppppppppppppppppp~~~",
   "~.FpppppppppppF.fpppppppppppppppppppp~~~",
   "~.FpppppppppppFf.pppppp~~~~~~~~~~~~~~~~~",
   "~.FXXXXXpXXXXXF.fpppppp~~~~pppppppppp~~~",
   "~.FXXXXXpXXXXXFffpppppp~~~~pppppppppp~~~",
   "~.Fpppppppppppppppppppppppppppppppppp~~~",
   "~.FppppppppppSpffppppppppppppp....ppp~~~",
   "~.Fppoooppooppp..ppppppppppppS.XX.ppp~rr",
   "~.Fpppppppppppp..ppppppppppppp.XX.ppp~~~",
   "~.Fpppppppppppp..pppppppppppppppppppp~~~",
   "~aaaaaaaaaaaaaaaapppaaaaaaaaaaapppp~~~~~",
   "~~~aaaaaaaaaaaaaapppaaaaaaaaaaapppp~~rr~",
   "~~~aaaaaaaaaaaaaapppaaaaaaaaaaaaaaa~~rr~",
   "~~~aaaaaaaaaaaaaapppaaaaaaaaaaaaaaa~~~~~",
   "~~~aaaaaaaaaaaaaapppaaaaaaaaaaaaaaa~~~~~"
  ],
  "warps": {
   "17,0": "north",
   "18,0": "north",
   "19,0": "north",
   "17,59": "south",
   "18,59": "south",
   "19,59": "south"
  },
  "doors": {
   "10,11": "gym1",
   "27,11": "gym2",
   "22,18": "center1",
   "5,17": "house1",
   "4,25": "house2",
   "13,25": "mart1",
   "31,26": "cafeteria",
   "27,38": "warehouse",
   "21,43": "house3"
  },
  "signs": {
   "7,12": "gym1",
   "23,11": "gym2",
   "8,17": "ja",
   "8,25": "zh",
   "15,21": "town",
   "26,26": "cafeteria",
   "23,38": "de",
   "29,52": "es",
   "13,51": "market"
  },
  "pts": {
   "gym1": [
    10,
    11
   ],
   "tent": [
    20,
    6
   ],
   "gym2": [
    27,
    11
   ],
   "center1": [
    22,
    18
   ],
   "house1": [
    5,
    17
   ],
   "house2": [
    4,
    25
   ],
   "mart1": [
    13,
    25
   ],
   "cafeteria": [
    31,
    26
   ],
   "warehouse": [
    27,
    38
   ],
   "house3": [
    21,
    43
   ],
   "statue": [
    31,
    53
   ],
   "rollcall": [
    21,
    7
   ],
   "lunch0": [
    32,
    27
   ],
   "lunch1": [
    33,
    28
   ],
   "lunch2": [
    34,
    28
   ],
   "lunch3": [
    35,
    28
   ],
   "lunch4": [
    36,
    28
   ],
   "booth": [
    5,
    46
   ],
   "seller": [
    11,
    42
   ],
   "granny": [
    8,
    37
   ],
   "fisher": [
    30,
    46
   ],
   "sailor": [
    35,
    40
   ],
   "kid": [
    13,
    16
   ],
   "trainer1": [
    10,
    23
   ],
   "trainer2": [
    24,
    52
   ],
   "giver1": [
    12,
    21
   ]
  },
  "morse": null
 },
 "cityDown": {
  "name": "합스 시티 · 시가지",
  "kind": "city",
  "zone": null,
  "art": "cityDown",
  "rows": [
   "TTTTTTTTTTTTTTTTTpppTTTTTTTTTTTTTTTTTTTT",
   "TTTTTTTTTTTTTTTTTpppTTTTTTTTTTTTTTTTTTTT",
   "TT...............ppp..................TT",
   "TT...............ppp..................TT",
   "TT.............L.ppp.L................TT",
   "TT...............ppp............fffff.TT",
   "TT.XXXXXXXXXXX...ppp............fffff.TT",
   "TT.XXXXXXXXXXX...ppp..................TT",
   "TT.XXXXXXXXXXX.L.ppp.L................TT",
   "TT.XXXXXXXXXXX...ppp............fffff.TT",
   "TT.XXXXXXXXXXX...ppp....XXXXXX..fffff.TT",
   "TT.XXXXXXXXXXX...ppp....XXXXXX........TT",
   "TT.XXXXXXXXXXX.L.ppp.L..XXXXXX........TT",
   "TT.XXXXXDDXXXXS..ppp...SXXXDXX........TT",
   "TTppppppppppppppppppppppppppppppppppppTT",
   "TTppppppppppppppppppppppppppppppppppppTT",
   "TTppppppppppppppppppppppppppppppppppppTT",
   "TT........ppppppppppppppppp...........TT",
   "TT........pLpppppppppppppLp...........TT",
   "TT........ppppppppppppppppp...........TT",
   "TT........pppbpppppppppbppp...........TT",
   "TT........pppppppXXXppppppp...XXXXX...TT",
   "TT.XXXXXXXXXpppppXXXppppppp...XXXXX...TT",
   "TT.XXXXXXXXXpppppXXXppppppp...XXXXX...TT",
   "TT.XXXXXXXXXpbpppppppppbppp...XXXXX...TT",
   "TT.XXXXXXXXXppppppppppppppp...XXXXX...TT",
   "TT.XXXXDXXXXpppppppppppppLp..SXXDXX...TT",
   "TT....ppp.ppppppppppppppppp....ppp....TT",
   "TTppppppppppppppppppppppppppppppppppppTT",
   "TTppppppppppppppppppppppppppppppppppppTT",
   "TTppppppppppppppppppppppppppppppppppppTT",
   "TT...............ppp..................TT",
   "TT...............ppp..................TT",
   "TT...............ppp..................TT",
   "TT..............LpppL.................TT",
   "TT.XXXXX.XXXXXX..ppp..................TT",
   "TT.XXXXX.XXXXXX..ppp..XXXXX.XXXXXXXXX.TT",
   "TT.XXXXX.XXXXXX..ppp..XXXXX.XXXXXXXXX.TT",
   "TT.XXDXX.XXDXXX..ppp..XXDXX.XXDXXXDXX.TT",
   "TTppppppppppppppppppppppppppppppppppppTT",
   "TTppppppppppppppppppppppppppppppppppppTT",
   "TTppppppppppppppppppppppppppppppppppppTT",
   "TT...............pppS.................TT",
   "TT.T...........T.ppp.XXXXXXXXXXXXXX...TT",
   "TT..ffff........LpppL.................TT",
   "TT..ffff.........ppp...ffff...........TT",
   "TT.........ffff..ppp...ffff...ffff....TT",
   "TT.........ffff..ppp..........ffff....TT",
   "TT...............ppp..................TT",
   "TT...............ppp..................TT",
   "TTTTTTTTTTTTTTTTTpppTTTTTTTTTTTTTTTTTTTT",
   "TTTTTTTTTTTTTTTTTpppTTTTTTTTTTTTTTTTTTTT"
  ],
  "warps": {
   "17,0": "north",
   "18,0": "north",
   "19,0": "north",
   "17,51": "south",
   "18,51": "south",
   "19,51": "south"
  },
  "doors": {
   "8,13": "cityhall",
   "9,13": "cityhall",
   "27,13": "gym3",
   "7,26": "apart1",
   "32,26": "morse",
   "5,38": "house4",
   "11,38": "house5",
   "24,38": "center2",
   "30,38": "house6",
   "34,38": "house7"
  },
  "signs": {
   "23,13": "gym3",
   "14,13": "fr",
   "29,26": "morse",
   "20,42": "park"
  },
  "pts": {
   "cityhall": [
    8,
    13
   ],
   "gym3": [
    27,
    13
   ],
   "fountain": [
    17,
    23
   ],
   "apart1": [
    7,
    26
   ],
   "morse": [
    32,
    26
   ],
   "house4": [
    5,
    38
   ],
   "house5": [
    11,
    38
   ],
   "center2": [
    24,
    38
   ],
   "house6": [
    30,
    38
   ],
   "house7": [
    34,
    38
   ],
   "lore": [
    15,
    25
   ],
   "oldman": [
    21,
    19
   ],
   "girl": [
    12,
    22
   ],
   "trainer3": [
    22,
    29
   ],
   "trainer4": [
    8,
    40
   ],
   "giver2": [
    27,
    45
   ],
   "clerk": [
    10,
    15
   ],
   "walker": [
    30,
    16
   ]
  },
  "morse": {
   "x": 486,
   "y": 305,
   "wins": [
    [
     16,
     66,
     9,
     10
    ],
    [
     35,
     66,
     9,
     10
    ],
    [
     16,
     99,
     9,
     10
    ],
    [
     35,
     99,
     9,
     10
    ]
   ]
  }
 },
 "citySchool": {
  "name": "합스 시티 · 학교 앞 거리",
  "kind": "city",
  "zone": null,
  "art": "citySchool",
  "rows": [
   "TTTTTTTTTTTTTTTTTpppTTTTTTTTTTTTTTTTTTTT",
   "TTTTTTTTTTTTTTTTTpppTTTTTTTTTTTTTTTTTTTT",
   "TT...............ppp..................TT",
   "TT...............ppp..................TT",
   "TT...............ppp..................TT",
   "TT..............LpppL.................TT",
   "TT....XXXXX......ppp........XXXXX.....TT",
   "TT...bXXXXXbXXXXXppp..XXXX.bXXXXXb....TT",
   "TT...bXXXXXbXXXXXppp..XXXX.bXXXXXb....TT",
   "TT..SbXXDXXbXXDXXppp..XDXX.bXXDXXbS...TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT...............ppp..................TT",
   "TT.fffffffffffff.ppp..................TT",
   "TT.fffffffffffff.ppp..................TT",
   "TT...............ppp..................TT",
   "TT..............LpppL.................TT",
   "TT....XXXXX......ppp........XXXXX.....TT",
   "TT...bXXXXXXXXXX.ppp.XXXXXXbXXXXXb....TT",
   "TT...bXXXXXXXXXX.ppp.XXXXXXbXXXXXb....TT",
   "TT..SbXXDXXXXDXX.ppp.XXXXXXbXXDXXbS...TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT...............ppp..................TT",
   "TT...............ppp.ffffffffffffffff.TT",
   "TT...............ppp.ffffffffffffffff.TT",
   "TT...............ppp..................TT",
   "TT..............LpppL.................TT",
   "TT....XXXXX......ppp..................TT",
   "TT...bXXXXXb.....ppp..XXXX..XXXXX.....TT",
   "TT...bXXXXXb.....ppp..XXXX..XXXXX.....TT",
   "TT..SbXXDXXb.....ppp..XDXX..XXDXX.....TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT.ppp............................ppp.TT",
   "TT.pppTTTTTTTTTTTTTTTTTTTTTTTTTTTTppp.TT",
   "TT.pppTTTTTTTTTTTTTTTTTTTTTTTTTTTTppp.TT",
   "TT.pppTTTTTTTTTTTTTTTTTTTTTTTTTTTTppp.TT",
   "TT.pppXXXXXXXXXXXXXXXXXXXXXXXXXXXXppp.TT",
   "TT.pppXXXXXXXXXXXXXXXXXXXXXXXXXXXXppp.TT",
   "TT.pppXXXXXXXXXXXXXXXXXXXXXXXXXXXXppp.TT",
   "TT.pppXXXXXXXXXXXXXXXXXXXXXXXXXXXXppp.TT",
   "TT.pppTTTTTTXXXXXXXDXXXXXXXTTTTTTTppp.TT",
   "TT.pppTTTTTTXXXXXX...XXXXXXTTTTTTTppp.TT",
   "TT.pppTTTTTTXXXXX.....XXXXXTTTTTTTppp.TT",
   "TT.pppTTTTTTXXXXX.....XXXXXTTTTTTTppp.TT",
   "TT.pppTTTTTTXXXXX.....XXXXXTTTTTTTppp.TT",
   "TT.pppTT....XXXXX.....XXXXX....TTTppp.TT",
   "TT.pppTT....XXXXXX...XXXXXX....TTTppp.TT",
   "TT.pppppppppppppSpppppSpppppppppppppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT....................................TT",
   "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
   "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT"
  ],
  "warps": {
   "17,0": "north",
   "18,0": "north",
   "19,0": "north"
  },
  "doors": {
   "8,9": "gym4",
   "30,9": "gym5",
   "8,21": "gym6",
   "30,21": "gym7",
   "8,33": "gym8",
   "30,33": "center3",
   "14,9": "house8",
   "23,9": "house9",
   "13,21": "house10",
   "23,33": "house11",
   "19,45": "school"
  },
  "signs": {
   "4,9": "gym4",
   "34,9": "gym5",
   "4,21": "gym6",
   "34,21": "gym7",
   "4,33": "gym8",
   "22,52": "school",
   "16,52": "letter"
  },
  "pts": {
   "gym4": [
    8,
    9
   ],
   "gym5": [
    30,
    9
   ],
   "gym6": [
    8,
    21
   ],
   "gym7": [
    30,
    21
   ],
   "gym8": [
    8,
    33
   ],
   "center3": [
    30,
    33
   ],
   "house8": [
    14,
    9
   ],
   "house9": [
    23,
    9
   ],
   "house10": [
    13,
    21
   ],
   "house11": [
    23,
    33
   ],
   "school": [
    19,
    45
   ],
   "grad": [
    23,
    53
   ],
   "freshman": [
    16,
    53
   ],
   "guard": [
    21,
    50
   ],
   "trainer5": [
    12,
    11
   ],
   "trainer6": [
    25,
    23
   ],
   "trainer7": [
    13,
    35
   ],
   "giver3": [
    24,
    11
   ],
   "jogger": [
    4,
    45
   ],
   "artist": [
    35,
    47
   ]
  },
  "morse": null
 },
 "gym1In": {
  "name": "합스 시티 · 물 체육관",
  "kind": "gym",
  "zone": null,
  "art": "gym1",
  "indoor": true,
  "rows": [
   "XXXXXXXXXXXXXXXXX",
   "XXXXXXXXXXXXXXXXX",
   "X...............X",
   "X...............X",
   "X...............X",
   "XXXXXXXXXXXXX...X",
   "X...............X",
   "X...XXXXXXXXXXXXX",
   "X...XXXXXXXXXXXXX",
   "X...............X",
   "XXXXXX.XXXXXXX..X",
   "X.........X.....X",
   "X.XXX.XXX.X.XXX.X",
   "X.XXX.XXX.X.XXX.X",
   "X.........X.....X",
   "X..XXXXXXXXXXX..X",
   "X...............X",
   "XXXXXXX...XXXXXXX",
   "XXXXXXX...XXXXXXX",
   "X...............X",
   "X.....X...X.....X",
   "X...............X",
   "XXXXXXXXMXXXXXXXX"
  ],
  "warps": {
   "8,22": "out"
  },
  "doors": {},
  "signs": {},
  "pts": {
   "leader": [
    8,
    2
   ],
   "guide": [
    9,
    20
   ],
   "trainer": [
    8,
    18
   ],
   "trainer2": [
    3,
    11
   ],
   "trainer3": [
    4,
    4
   ],
   "entry": [
    8,
    21
   ]
  }
 },
 "gym2In": {
  "name": "합스 시티 · 격투 체육관",
  "kind": "gym",
  "zone": null,
  "art": "gym2",
  "indoor": true,
  "rows": [
   "XXXXXXXXXXXXXXXXX",
   "XXXXXXXXXXXXXXXXX",
   "X...............X",
   "X...............X",
   "X...............X",
   "X.XXXXXXXXXXX.X.X",
   "X.X.........X.X.X",
   "X.X.XXXXX...X.X.X",
   "X.X.X...X...X.X.X",
   "X...X.X.XXXXX.X.X",
   "XXX.X.X.......X.X",
   "X...X.XXXXXXXXX.X",
   "X.XXX...........X",
   "X.....XXX.XXXXX.X",
   "X.XXX.X.....X...X",
   "X.X...X.XXX.X.XXX",
   "X.X.XXX.X...X...X",
   "X.X.....X.XXXXX.X",
   "X.XXXXX.X.......X",
   "X...............X",
   "X.....X...X.....X",
   "X...............X",
   "XXXXXXXXMXXXXXXXX"
  ],
  "warps": {
   "8,22": "out"
  },
  "doors": {},
  "signs": {},
  "pts": {
   "leader": [
    8,
    2
   ],
   "guide": [
    9,
    20
   ],
   "trainer": [
    13,
    18
   ],
   "trainer2": [
    8,
    14
   ],
   "trainer3": [
    10,
    7
   ],
   "entry": [
    8,
    21
   ]
  }
 },
 "gym3In": {
  "name": "합스 시티 · 고스트 체육관",
  "kind": "gym",
  "zone": null,
  "art": "gym3",
  "indoor": true,
  "rows": [
   "XXXXXXXXXXXXXXXXX",
   "XXXXXXXXXXXXXXXXX",
   "X...............X",
   "X...............X",
   "X...............X",
   "XXXXXXXX.XXXXXXXX",
   "XX.............XX",
   "XX.XXXXXXXXXXX.XX",
   "XX.X.........X.XX",
   "XX.X.X.....X.X.XX",
   "XX.X.........X.XX",
   "XX.XXXXX.XXXXXXXX",
   "XX.............XX",
   "XXXXXXXXXXXXXX.XX",
   "X...............X",
   "X.X.X.XXXXX.X.X.X",
   "X.....X...X.....X",
   "X.X.X.X...X.X.X.X",
   "X...............X",
   "X...............X",
   "X.....X...X.....X",
   "X...............X",
   "XXXXXXXXMXXXXXXXX"
  ],
  "warps": {
   "8,22": "out"
  },
  "doors": {},
  "signs": {},
  "pts": {
   "leader": [
    8,
    2
   ],
   "guide": [
    9,
    20
   ],
   "trainer": [
    13,
    18
   ],
   "trainer2": [
    8,
    16
   ],
   "trainer3": [
    8,
    9
   ],
   "entry": [
    8,
    21
   ]
  }
 },
 "gym4In": {
  "name": "합스 시티 · 불꽃 체육관",
  "kind": "gym",
  "zone": null,
  "art": "gym4",
  "indoor": true,
  "rows": [
   "XXXXXXXXXXXXXXXXX",
   "XXXXXXXXXXXXXXXXX",
   "X...............X",
   "X...............X",
   "X...............X",
   "XXXXXXXXXXXXX.XXX",
   "XXXXXXXXXXXXX.XXX",
   "X...............X",
   "X.XX.XXXXXXXXXXXX",
   "X.X.............X",
   "X.X.XXXXXXXXXX..X",
   "X.X.XXXXXXXXXX.XX",
   "X.X............XX",
   "XXXXXXXXXXXXX.XXX",
   "X...............X",
   "XXX.XXXXXXXXXXXXX",
   "XXX.XXXXXXXXXXXXX",
   "X...............X",
   "X.XXXXX...XXXXX.X",
   "X...............X",
   "X.....X...X.....X",
   "X...............X",
   "XXXXXXXXMXXXXXXXX"
  ],
  "warps": {
   "8,22": "out"
  },
  "doors": {},
  "signs": {},
  "pts": {
   "leader": [
    8,
    2
   ],
   "guide": [
    9,
    20
   ],
   "trainer": [
    8,
    17
   ],
   "trainer2": [
    1,
    10
   ],
   "trainer3": [
    12,
    4
   ],
   "entry": [
    8,
    21
   ]
  }
 },
 "gym5In": {
  "name": "합스 시티 · 풀 체육관",
  "kind": "gym",
  "zone": null,
  "art": "gym5",
  "indoor": true,
  "rows": [
   "XXXXXXXXXXXXXXXXX",
   "XXXXXXXXXXXXXXXXX",
   "X...............X",
   "X...............X",
   "X...............X",
   "XXXXXX.XXXXXXXXXX",
   "XX...X.........XX",
   "XX.X.XXXXXXXXX.XX",
   "XX.X.........X.XX",
   "XX.XXXXXXX.X.X.XX",
   "XX.......X.X...XX",
   "XXXXXXXX.X.XXXXXX",
   "XX.....X.X.....XX",
   "XX.XXX.X.XXXXX.XX",
   "XX.X...X.......XX",
   "XX.X.XXXXXXXXX.XX",
   "XX.X...........XX",
   "XX.XXXXXX.XXXXXXX",
   "X...............X",
   "X...............X",
   "X.....X...X.....X",
   "X...............X",
   "XXXXXXXXMXXXXXXXX"
  ],
  "warps": {
   "8,22": "out"
  },
  "doors": {},
  "signs": {},
  "pts": {
   "leader": [
    8,
    2
   ],
   "guide": [
    9,
    20
   ],
   "trainer": [
    12,
    18
   ],
   "trainer2": [
    5,
    14
   ],
   "trainer3": [
    3,
    6
   ],
   "entry": [
    8,
    21
   ]
  }
 },
 "gym6In": {
  "name": "합스 시티 · 전기 체육관",
  "kind": "gym",
  "zone": null,
  "art": "gym6",
  "indoor": true,
  "rows": [
   "XXXXXXXXXXXXXXXXX",
   "XXXXXXXXXXXXXXXXX",
   "X...............X",
   "X...............X",
   "X...............X",
   "XXXXXXX...XXXXXXX",
   "X...............X",
   "X.X.X.X.X.X.X.X.X",
   "X...............X",
   "XXXXXX.XXXXXXXXXX",
   "X...............X",
   "X.X.X.X.X.X.X.X.X",
   "X...............X",
   "XXXXXXXXXXXX.XXXX",
   "X...............X",
   "X.X.X.X.X.X.X.X.X",
   "X...............X",
   "XXXX.XXXXXXXXXXXX",
   "X...............X",
   "X...............X",
   "X.....X...X.....X",
   "X...............X",
   "XXXXXXXXMXXXXXXXX"
  ],
  "warps": {
   "8,22": "out"
  },
  "doors": {},
  "signs": {},
  "pts": {
   "leader": [
    8,
    2
   ],
   "guide": [
    9,
    20
   ],
   "trainer": [
    10,
    16
   ],
   "trainer2": [
    7,
    12
   ],
   "trainer3": [
    13,
    8
   ],
   "entry": [
    8,
    21
   ]
  }
 },
 "gym7In": {
  "name": "합스 시티 · 페어리 체육관",
  "kind": "gym",
  "zone": null,
  "art": "gym7",
  "indoor": true,
  "rows": [
   "XXXXXXXXXXXXXXXXX",
   "XXXXXXXXXXXXXXXXX",
   "X...............X",
   "X...............X",
   "X...............X",
   "X.XXXXXXXXXXXXX.X",
   "X.X...........X.X",
   "X.X.XXXXX.XXX.X.X",
   "X...X...X.X...X.X",
   "XXX.X...X.X.XXX.X",
   "X...X...X.X.....X",
   "X.XXXX.XX.XXXXXXX",
   "X...............X",
   "X.XXX.XXXXX.XXX.X",
   "X.X...X...X...X.X",
   "X.X.X.X.X.X.X.X.X",
   "X.X...X...X...X.X",
   "X.XX.XXX.XXX.XX.X",
   "X...............X",
   "X...............X",
   "X.....X...X.....X",
   "X...............X",
   "XXXXXXXXMXXXXXXXX"
  ],
  "warps": {
   "8,22": "out"
  },
  "doors": {},
  "signs": {},
  "pts": {
   "leader": [
    8,
    2
   ],
   "guide": [
    9,
    20
   ],
   "trainer": [
    3,
    18
   ],
   "trainer2": [
    13,
    18
   ],
   "trainer3": [
    6,
    9
   ],
   "entry": [
    8,
    21
   ]
  }
 },
 "gym8In": {
  "name": "합스 시티 · 드래곤 체육관",
  "kind": "gym",
  "zone": null,
  "art": "gym8",
  "indoor": true,
  "rows": [
   "XXXXXXXXXXXXXXXXX",
   "XXXXXXXXXXXXXXXXX",
   "X...............X",
   "X...............X",
   "X...............X",
   "XXXXXXXXXXXX...XX",
   "XX.........X.X.XX",
   "XX.XXXXXXX.X...XX",
   "XX.X.....X.XX.XXX",
   "XX.X.XXX.X.....XX",
   "XX.X.X...XXXXX.XX",
   "XX.X.XXXXX.....XX",
   "XX.X.......XXX.XX",
   "XX.XXXXXXXXX...XX",
   "XX.............XX",
   "XXXXX.XXXXXXXXXXX",
   "X...X.......X...X",
   "X...............X",
   "X..X.........X..X",
   "X...............X",
   "X.....X...X.....X",
   "X...............X",
   "XXXXXXXXMXXXXXXXX"
  ],
  "warps": {
   "8,22": "out"
  },
  "doors": {},
  "signs": {},
  "pts": {
   "leader": [
    8,
    2
   ],
   "guide": [
    9,
    20
   ],
   "trainer": [
    10,
    18
   ],
   "trainer2": [
    8,
    14
   ],
   "trainer3": [
    6,
    10
   ],
   "entry": [
    8,
    21
   ]
  }
 }
};
