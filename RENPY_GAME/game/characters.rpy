# RENPY_GAME/game/characters.rpy -- ZnT2 cast (Stage 4).
# Source of speaking codes: JA canon, SOURCE/converted_resourses/events_full/*.txt,
#   DISPNAME ... name=<JA> [voice=N] tagname=dispname (39 unique JA names).
#   See WORKFLOW/reports/cast_progress.md for counts, voice-id ranges and status.
# EN display names are PROVISIONAL until Stage 5: romanizations of Japanese
#   names, not an author-approved English localization. No reading invented
#   for リシュ / ガレット / クリス (see WORKFLOW/reports/game2_canon.md, S12).
# Colors for returning cast are inherited UI values from ZnT1 (styling only,
#   not a canon claim). New speakers use the neutral UI color.
# Code == prefix of voice names ch<N>_<code>_<NNN> generated in Stage 6.

# --- JA-confirmed DISPNAME speakers -------------------------------------
define s      = Character(_("Saito"),          color="#3874a3") # サイト
define l      = Character(_("Louise"),         color="#fd7589") # ルイズ
define cr     = Character(_("Chris"),          color="#797979") # クリス
define k      = Character(_("Kirche"),         color="#e36566") # キュルケ
define si     = Character(_("Siesta"),         color="#535a6a") # シエスタ
define h      = Character(_("Henrietta"),      color="#782163") # アンリエッタ
define t      = Character(_("Tabitha"),        color="#b4dfec") # タバサ
define ri     = Character(_("Rishu"),          color="#797979") # リシュ
define d      = Character(_("Derflinger"),     color="#9d996b") # デルフリンガー
define m      = Character(_("Montmorency"),    color="#e2d79d") # モンモランシー
define g      = Character(_("Guiche"),         color="#f3e69d") # ギーシュ
define ric    = Character(_("Young Rishu"),    color="#797979") # 少女リシュ
define o      = Character(_("Osmond"),         color="#ddd7d4") # オスマン
define c      = Character(_("Colbert"),        color="#5e5b51") # コルベール
define ga     = Character(_("Garetto"),        color="#797979") # ガレット
define gam    = Character(_("Male Garetto"),   color="#797979") # 男声ガレット
define cr6    = Character(_("Six-Year-Old Chris"), color="#797979") # ６歳のクリス

# --- JA-confirmed NPC / system speakers ---------------------------------
define slime    = Character(_("Slime"),                    color="#797979") # スライム
define bc       = Character(_("Broadcast Committee Member"), color="#797979") # 放送委員
define fortune  = Character(_("Fortune Teller"),           color="#797979") # 占い師
define master   = Character(_("Master"),                   color="#797979") # 師匠
define scalon   = Character(_("Scalon"),                   color="#797979") # スカロン
define clerk    = Character(_("Clerk"),                    color="#797979") # 店員
define sg_a     = Character(_("Schoolgirl A"),             color="#797979") # 女子生徒Ａ
define sg_b     = Character(_("Schoolgirl B"),             color="#797979") # 女子生徒Ｂ
define sg_c     = Character(_("Schoolgirl C"),             color="#797979") # 女子生徒Ｃ
define sg_d     = Character(_("Schoolgirl D"),             color="#797979") # 女子生徒Ｄ
define sb_a     = Character(_("Schoolboy A"),              color="#797979") # 男子生徒Ａ
define sb_b     = Character(_("Schoolboy B"),              color="#797979") # 男子生徒Ｂ
define sb_c     = Character(_("Schoolboy C"),              color="#797979") # 男子生徒Ｃ
define sb_d     = Character(_("Schoolboy D"),              color="#797979") # 男子生徒Ｄ
define sb_e     = Character(_("Schoolboy E"),              color="#797979") # 男子生徒Ｅ
define salary   = Character(_("Salaryman"),                color="#797979") # サラリーマン
define lib      = Character(_("Library Committee Member"), color="#797979") # 図書委員
define merchant = Character(_("Merchant"),                 color="#797979") # 商人
define club_a   = Character(_("Club Member A"),            color="#797979") # 部員Ａ
define club_b   = Character(_("Club Member B"),            color="#797979") # 部員Ｂ
define sysc     = Character(_("System"),                   color="#797979") # システム
define unk      = Character(_("???"),                      color="#000000") # ？？？

# Thoughts: not a DISPNAME speaker; defined by the shape of the line
# (text in parentheses / no name box) after the ZnT1 convention.
define th = Character(None,
    what_italic=True,
    what_color="#3874a3",
    window_style='thought_window'
)

# ----------------------------------------------------------------------------
#  Common entity registry. Portrait/sprite assets for ZnT2 are NOT identified
#  yet: WORKFLOW/references/image_id_map.csv carries surrogate ids only, and the source
#  uses symbolic STAGE/EV names instead of image=+K. Empty values are an
#  explicit "no registered asset", not a guess. Stage 6 may fill them from
#  evidence. Key spelling "choise" is the project convention (do not fix).
# ----------------------------------------------------------------------------
define char_data = {
    "saito": {
        "name": "Saito", "color": "#3874a3",
        "description": "JA speaking name: サイト (voice 14562..25286).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "louise": {
        "name": "Louise", "color": "#fd7589",
        "description": "JA speaking name: ルイズ (voice 9652..14561).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "chris": {
        "name": "Chris", "color": "#797979",
        "description": "JA speaking name: クリス (voice 1330..3539). Full name from S12 is PROVISIONAL (EXTERNAL), not used.",
        "portrait_choise": "", "sprite_choise": "",
    },
    "kirche": {
        "name": "Kirche", "color": "#e36566",
        "description": "JA speaking name: キュルケ (voice 3856..5787).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "siesta": {
        "name": "Siesta", "color": "#535a6a",
        "description": "JA speaking name: シエスタ (voice 25485..27463).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "henrietta": {
        "name": "Henrietta", "color": "#782163",
        "description": "JA speaking name: アンリエッタ (voice 0..1329).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "tabitha": {
        "name": "Tabitha", "color": "#b4dfec",
        "description": "JA speaking name: タバサ (voice 27464..28836).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "rishu": {
        "name": "Rishu", "color": "#797979",
        "description": "JA speaking name: リシュ (voice 8067..9239). Reading PROVISIONAL (ROMANIZATION).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "derflinger": {
        "name": "Derflinger", "color": "#9d996b",
        "description": "JA speaking name: デルフリンガー (voice 5788..6410).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "montmorency": {
        "name": "Montmorency", "color": "#e2d79d",
        "description": "JA speaking name: モンモランシー (voice 7122..7558).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "guiche": {
        "name": "Guiche", "color": "#f3e69d",
        "description": "JA speaking name: ギーシュ (voice 6685..7121).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "young_rishu": {
        "name": "Young Rishu", "color": "#797979",
        "description": "JA speaking name: 少女リシュ (voice 9244..9647).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "osmond": {
        "name": "Osmond", "color": "#ddd7d4",
        "description": "JA speaking name: オスマン (voice 7749..8066).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "colbert": {
        "name": "Colbert", "color": "#5e5b51",
        "description": "JA speaking name: コルベール (voice 3542..3855).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "garetto": {
        "name": "Garetto", "color": "#797979",
        "description": "JA speaking name: ガレット (voice 6437..6684). Reading PROVISIONAL (ROMANIZATION).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "male_garetto": {
        "name": "Male Garetto", "color": "#797979",
        "description": "JA speaking name: 男声ガレット (voice 7559..7748).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "six_year_chris": {
        "name": "Six-Year-Old Chris", "color": "#797979",
        "description": "JA speaking name: ６歳のクリス (voice 3540..3541).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "slime": {
        "name": "Slime", "color": "#797979",
        "description": "JA speaking name: スライム (voice 25321..25380).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "broadcast_committee": {
        "name": "Broadcast Committee Member", "color": "#797979",
        "description": "JA speaking name: 放送委員 (voice 25449..25484); also displayed as ミスコン司会.",
        "portrait_choise": "", "sprite_choise": "",
    },
    "fortune_teller": {
        "name": "Fortune Teller", "color": "#797979",
        "description": "JA speaking name: 占い師 (voice 25287..25313).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "master": {
        "name": "Master", "color": "#797979",
        "description": "JA speaking name: 師匠 (voice 28837..28852).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "scalon": {
        "name": "Scalon", "color": "#797979",
        "description": "JA speaking name: スカロン (voice 6411..6424). Reading PROVISIONAL (ROMANIZATION).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "clerk": {
        "name": "Clerk", "color": "#797979",
        "description": "JA speaking name: 店員 (voice 25389..25400).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "schoolgirl_a": {
        "name": "Schoolgirl A", "color": "#797979",
        "description": "JA speaking name: 女子生徒Ａ (voice 25401..25411).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "schoolgirl_b": {
        "name": "Schoolgirl B", "color": "#797979",
        "description": "JA speaking name: 女子生徒Ｂ (voice 25412..25413).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "schoolgirl_c": {
        "name": "Schoolgirl C", "color": "#797979",
        "description": "JA speaking name: 女子生徒Ｃ (voice 25414..25414).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "schoolgirl_d": {
        "name": "Schoolgirl D", "color": "#797979",
        "description": "JA speaking name: 女子生徒Ｄ (voice 25415..25415).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "schoolboy_a": {
        "name": "Schoolboy A", "color": "#797979",
        "description": "JA speaking name: 男子生徒Ａ (voice 25416..25426).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "schoolboy_b": {
        "name": "Schoolboy B", "color": "#797979",
        "description": "JA speaking name: 男子生徒Ｂ (voice 25427..25432).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "schoolboy_c": {
        "name": "Schoolboy C", "color": "#797979",
        "description": "JA speaking name: 男子生徒Ｃ (voice 25433..25437).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "schoolboy_d": {
        "name": "Schoolboy D", "color": "#797979",
        "description": "JA speaking name: 男子生徒Ｄ (voice 25438..25439).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "schoolboy_e": {
        "name": "Schoolboy E", "color": "#797979",
        "description": "JA speaking name: 男子生徒Ｅ (voice 25440..25440).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "salaryman": {
        "name": "Salaryman", "color": "#797979",
        "description": "JA speaking name: サラリーマン (voice 25381..25388).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "library_committee": {
        "name": "Library Committee Member", "color": "#797979",
        "description": "JA speaking name: 図書委員 (voice 25314..25317).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "merchant": {
        "name": "Merchant", "color": "#797979",
        "description": "JA speaking name: 商人 (voice 25318..25320).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "club_a": {
        "name": "Club Member A", "color": "#797979",
        "description": "JA speaking name: 部員Ａ (voice 25441..25442).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "club_b": {
        "name": "Club Member B", "color": "#797979",
        "description": "JA speaking name: 部員Ｂ (voice 25443..25443).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "system": {
        "name": "System", "color": "#797979",
        "description": "JA speaking name: システム (no voice).",
        "portrait_choise": "", "sprite_choise": "",
    },
    "unknown": {
        "name": "???", "color": "#000000",
        "description": "JA speaking name: ？？？ (no voice); also used as CH disp= alias.",
        "portrait_choise": "", "sprite_choise": "",
    },
    "thoughts": {
        "name": "Thoughts", "color": "#3874a3",
        "description": "Thought lines (parenthesized / no name box); not a DISPNAME speaker.",
        "portrait_choise": "", "sprite_choise": "",
    },
}
