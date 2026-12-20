// tools/build_city.py 가 만듦 — 손으로 고치지 말 것. 합스 시티 지도 (칸 · 문 · 표지판 · 자리 이름). 대사 · 사람 = safari-city-data.js
export const CITY = {
 "cityHarbor": {
  "name": "합스 시티 · 항구 마을",
  "kind": "city",
  "zone": null,
  "art": "cityHarbor",
  "rows": [
   "TTTTTTTTTTTTTTTT.....TTTTTTTTTTTTTT~~~~~",
   "TTTTTTTTTTTTTTTT.....TTTTTTTTTTTTTT~~~~~",
   "TTTTTTTTTTTTTTTF.....FTTTTTTTTTTTTT~~~~~",
   "TTTTTTTTTTTTTTTF.....FTTTTTTTTTTTTT~~~~~",
   "~TTTTTTTTTTTTTTF.....FTTTTTTTTTTTTT~~~r~",
   "~TTTTTTTTTTTTTTF.....FTTTTTTTTTTTTT~~~~~",
   "~TTTTTTTTTTTTTTF.....FTTTTTTTTTTTTT~~r~~",
   "~TTFFFFFXXXXXFFF.....FFFFXXXXXXXTTT~~~~~",
   "~TTF....XXXXX...o...o....XXXXXXXTTT~~~~~",
   "~TTF...bXXXXXb...ppp.....XXXXXXX~~~~~~~~",
   "~~TF...bXXXXXb...ppp.....XXXXXXX~~~~~~~~",
   "~~TF...bXXDXXb...ppp....SXXXDXXX~~~~~~~~",
   "~~~F...Spppppppppppppppppppppp........~~",
   "~~~F....pppppppppppppppppppppp........~~",
   "~~~F....pppppppppppppppppppppp........~r",
   "~~~F.....ppp....................jjjjj.~~",
   "~~~FXXXX.pppXXXXX...............~~~~~~~~",
   "~~XFXXXX.pppXXXXX.....F.~~~~~~~~~~~r~~~~",
   "~~XFXDXXSpppXXDXX.....F~~~~~~~~~~r~~~~~~",
   "~~XF.ppppppppppppppp..F~~~~~~~~~~~~r~~~~",
   "~FFF.ppppppppppppppp..F~~~~~~~~~~~~~~~~~",
   "~F.......ppp....Sppp..F~~~~~~~~~~~~~~~~~",
   "~FXXXXX..ppp.....ppp..F~~pppppppppppp~~~",
   "~FXXXXX..pppXXXX.ppp..F~~p..XXXXXX..p~~~",
   "~FXXXXX..pppXXXX.ppp..F~~p.bXXXXXXb.p~~~",
   "~FXXDXX.SpppXDXX.pppppppppSbXXXXXXb.p~~~",
   "~F.ppppppppppppppppppppppp..XXDDXX..p~~~",
   "~F.ppppppppppppppppppppppp..........p~~~",
   "~F.......ppp.....pppppppppp........pp~~~",
   "~F.......ppp.....ppp..F~~pppppppppppp~~~",
   "~F.......ppp.....ppp..F~~~~~~~~~~~~~~~~~",
   "~FFFFFFFopppoFF..ppp..F~XXXXXXXX~~~~~~~~",
   "~FppoppppppppoF..ppp..FXXXXXXXXXXXXXXXX~",
   "~FppooopppppopF..ppp..FFXXXXXXXXXXXXXXX~",
   "~FpooooppppoopF..ppp.XXXXXXXXXXX~~~~~~~~",
   "~FpoooooppooopF..ppp.XXXXXXXXXXX~~~~~~~~",
   "~FpoooopppppopF..ppp....XXXXXXXX~~~~~~~~",
   "~FppooppppooopF..ppp....XXXXXXXX~~~~~~~~",
   "~FppoopppoopopF..ppp...SXXDXXXXXp~~~~~~~",
   "~FppppppppppppF..pppppppppppppppppppopp~",
   "~FXXXXpoopXXXpF..pppppppppppppppppppppo~",
   "~FXXXXpoppXXXpF..pppXXXXXXXXXXppppppppp~",
   "~FXooppopppoopF..pppXXXXXXXXXXppp~~~~~~~",
   "~FXoppppppppooF..pppXDXXXXXXXXppp~~~~~~~",
   "~FXXXXpoppXXXpF..pppppppppppppppp~~~~~~~",
   "~FXXXXpoopXXXpF..pppppppppppppppp~~~~~~~",
   "~FXopppoopppppF..ppppppppppppppop~~~~~~~",
   "~FoppppppppppoF..pppj~~~~~~~~~~~~~~~~~~~",
   "~FXXXXppppXXXpF..pppj~~~~~~~~~~~~~~~~~~~",
   "~FXXXXppopXXXpF..pppj~~~~~~~pppppppppp~~",
   "~FpoopppppppopS..ppppppppppppppppppppp~~",
   "~Fpoppppopppppppppppppppppppppp....ppp~~",
   "~Fpoopooppooopppppppppppppppppp.XX.ppp~~",
   "~Fppppooooooop...pppppppppppppS.DD.ppp~~",
   "~.pppppppppppp...pppjaaaaaaappppppppppa~",
   "~~aaaaaappjjjjjjjpppjaaaaaaappppppppppa~",
   "~~~aaaaaaaaaaaajjpppjaaaaaaaaaaappaaaaa~",
   "~~~~~~aaaaaaaaaajhhhjaaaaaaaaaaahhaaa~r~",
   "~~r~r~~~aaaaaaaaaaaaaaaaaaaaaaaaaaaaa~~~",
   "r~~~~~~~aaaaaaaaaaaaaaaaaaaaaaaaaaaaa~~r"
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
   "28,11": "hall1",
   "14,18": "center1",
   "5,18": "house1",
   "4,25": "house2",
   "13,25": "mart1",
   "30,26": "cafeteria",
   "31,26": "cafeteria",
   "26,38": "warehouse",
   "21,43": "house3",
   "32,53": "lighthouse",
   "33,53": "lighthouse"
  },
  "signs": {
   "7,12": "gym1",
   "24,11": "hall",
   "8,18": "ja",
   "8,25": "zh",
   "16,21": "town",
   "26,25": "cafeteria",
   "23,38": "de",
   "30,53": "es",
   "14,50": "market"
  },
  "pts": {
   "gym1": [
    10,
    11
   ],
   "tent": [
    18,
    8
   ],
   "hall1": [
    28,
    11
   ],
   "center1": [
    14,
    18
   ],
   "house1": [
    5,
    18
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
    30,
    26
   ],
   "warehouse": [
    26,
    38
   ],
   "house3": [
    21,
    43
   ],
   "statue": [
    32,
    53
   ],
   "rollcall": [
    20,
    9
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
   "shop1": [
    5,
    42
   ],
   "shop2": [
    11,
    46
   ],
   "shop3": [
    5,
    50
   ],
   "booth": [
    5,
    46
   ],
   "granny": [
    9,
    36
   ],
   "fisher": [
    25,
    46
   ],
   "sailor": [
    36,
    40
   ],
   "kid": [
    19,
    17
   ],
   "club": [
    9,
    47
   ],
   "trainer1": [
    11,
    57
   ],
   "trainer2": [
    26,
    56
   ],
   "tbeach3": [
    35,
    58
   ],
   "giver1": [
    13,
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
   "~~~~~~~~aaaaaaaaaaaaaaaaaaaaaaaaaaaaa~~~",
   "~~~~~~~aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa~~~",
   "~~~~~aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa~~",
   "~~~aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa~",
   "TTTTTTTTTTTTTTTT.hhh.TTTTTTTTTTTTTTTTTTT",
   "TTTTTTTTTTTTTTTT.ppp.TTTTTTTTTTTTTTTTTTT",
   "TT.............L.ppp.L................TT",
   "TT...............ppp............fffff.TT",
   "TT.XXXXXXXXXXX...ppp............fffff.TT",
   "TT.XXXXXXXXXXX...ppp..................TT",
   "TT.XXXXXXXXXXX.L.ppp.L................TT",
   "TT.XXXXXXXXXXX...ppp............fffff.TT",
   "TT.XXXXXXXXXXX...ppp.....XXXXX..fffff.TT",
   "TT.XXXXXXXXXXX...ppp....bXXXXXb.......TT",
   "TT.XXXXXXXXXXX.L.ppp.L..bXXXXXb.......TT",
   "TT.XXXXXDDXXXXS..ppp...SbXXDXXb.......TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT...........ppppppppppp..............TT",
   "TT...........LpppppppppL..............TT",
   "TT...........ppppppppppp..............TT",
   "TT...........ppbpppppbpp..............TT",
   "TT...........ppppXXXpppp......XXXXX...TT",
   "TT.XXXXXXXXX.ppppXXXpppp......XXXXX...TT",
   "TT.XXXXXXXXX.ppppXXXpppp......XXXXX...TT",
   "TT.XXXXXXXXX.ppbpppppbpp......XXXXX...TT",
   "TT.XXXXXXXXX.ppppppppppp......XXXXX...TT",
   "TT.XXXXDXXXX.LpppppppppL.....SXXDXX...TT",
   "TT....ppp....ppppppppppp.......ppp....TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT...............ppp..................TT",
   "TT...............ppp..................TT",
   "TT...............ppp..................TT",
   "TT..............LpppL.................TT",
   "TT.XXXXX.XXXXXX..ppp..................TT",
   "TT.XXXXX.XXXXXX..ppp..XXXXX.XXXXXXXXX.TT",
   "TT.XXXXX.XXXXXX..ppp..XXXXX.XXXXXXXXX.TT",
   "TT.XXDXX.XXDXXX..ppp..XXDXX.XXDXXXDXX.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
   "TT...............ppp.S................TT",
   "TT...............ppp..................TT",
   "TT..ffff........LpppL........ffff.....TT",
   "TT..ffff.........ppp.........ffff.....TT",
   "TT.........ffff..ppp..ffff............TT",
   "TT.........ffff..ppp..ffff............TT",
   "TT...............ppp..................TT",
   "TT...............ppp..................TT",
   "TTTTTTTTTTTTTTTTTpppTTTTTTTTTTTTTTTTTTTT",
   "TTTTTTTTTTTTTTTTTpppTTTTTTTTTTTTTTTTTTTT"
  ],
  "warps": {
   "17,0": "north",
   "18,0": "north",
   "19,0": "north",
   "17,53": "south",
   "18,53": "south",
   "19,53": "south"
  },
  "doors": {
   "8,15": "cityhall",
   "9,15": "cityhall",
   "27,15": "gym2",
   "7,28": "apart1",
   "32,28": "morse",
   "5,40": "house4",
   "11,40": "house5",
   "24,40": "center2",
   "30,40": "house6",
   "34,40": "house7"
  },
  "signs": {
   "23,15": "gym2",
   "14,15": "fr",
   "29,28": "morse",
   "21,44": "park"
  },
  "pts": {
   "cityhall": [
    8,
    15
   ],
   "gym2": [
    27,
    15
   ],
   "fountain": [
    17,
    25
   ],
   "apart1": [
    7,
    28
   ],
   "morse": [
    32,
    28
   ],
   "house4": [
    5,
    40
   ],
   "house5": [
    11,
    40
   ],
   "center2": [
    24,
    40
   ],
   "house6": [
    30,
    40
   ],
   "house7": [
    34,
    40
   ],
   "lore": [
    15,
    27
   ],
   "oldman": [
    22,
    21
   ],
   "girl": [
    12,
    24
   ],
   "giver2": [
    27,
    47
   ],
   "clerk": [
    10,
    17
   ],
   "walker": [
    30,
    18
   ],
   "exam": [
    4,
    19
   ],
   "tip": [
    33,
    19
   ],
   "lingo": [
    16,
    12
   ]
  },
  "morse": {
   "x": 486,
   "y": 337,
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
   "TT....XXXXX......ppp........XXXXX.....TT",
   "TT...bXXXXXbXXXXXppp..XXXX.bXXXXXb....TT",
   "TT...bXXXXXbXXXXXppp..XXXX.bXXXXXb....TT",
   "TT..SbXXDXXbXXDXXppp..XDXX.bXXDXXbS...TT",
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
   "TT.pppFFFFFFFFFFF.ppp.FFFFFFFFFFFFppp.TT",
   "TT.ppp............ppp.............ppp.TT",
   "TT.ppp.ffffffffS.opppo.Sfffffffff.ppp.TT",
   "TT.pppppppppppppppppppppppppppppppppp.TT",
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
   "8,9": "gym3",
   "30,9": "gym4",
   "8,21": "gym5",
   "30,21": "gym6",
   "8,33": "gym7",
   "30,33": "gym8",
   "14,9": "house8",
   "23,9": "house9",
   "13,21": "house10",
   "23,33": "house11",
   "14,33": "house12",
   "19,45": "school"
  },
  "signs": {
   "4,9": "gym3",
   "34,9": "gym4",
   "4,21": "gym5",
   "34,21": "gym6",
   "4,33": "gym7",
   "34,33": "gym8",
   "23,54": "school",
   "15,54": "letter"
  },
  "pts": {
   "gym3": [
    8,
    9
   ],
   "gym4": [
    30,
    9
   ],
   "gym5": [
    8,
    21
   ],
   "gym6": [
    30,
    21
   ],
   "gym7": [
    8,
    33
   ],
   "gym8": [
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
   "house12": [
    14,
    33
   ],
   "school": [
    19,
    45
   ],
   "grad": [
    23,
    56
   ],
   "freshman": [
    16,
    56
   ],
   "guard": [
    21,
    50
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
   ],
   "parcel": [
    21,
    13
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
