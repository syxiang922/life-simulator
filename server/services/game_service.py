import random
import json
import httpx
import re
from config import settings
from log_service import send_log

TALENTS = {
    "modern": {
        "common": [
            {"name": "乐天派", "desc": "天生的乐观主义者，笑容是你的通行证", "effect": "family"},
            {"name": "夜猫子", "desc": "越夜越精神，灵感总在深夜降临", "effect": "intelligence"},
            {"name": "手艺人", "desc": "心灵手巧，什么东西到你手里都能变废为宝", "effect": "intelligence"},
            {"name": "美食家", "desc": "对美食有极高的鉴赏力，吃遍天下无敌手", "effect": "health"},
            {"name": "文艺青年", "desc": "骨子里的文艺气质，生活处处是诗", "effect": "intelligence"},
            {"name": "厨艺精湛", "desc": "做出的饭菜让人赞不绝口，朋友圈的厨神", "effect": "health"},
            {"name": "摄影眼", "desc": "善于发现美的瞬间，随手一拍就是大片", "effect": "appearance"},
            {"name": "冷静沉着", "desc": "遇事不慌，泰山崩于前而色不变", "effect": "intelligence"},
            {"name": "学霸体质", "desc": "学习效率比别人高一倍，考试从不怯场", "effect": "intelligence"},
            {"name": "交际花", "desc": "走到哪都能交到朋友，人脉就是你的资产", "effect": "family"},
            {"name": "短视频达人", "desc": "天生的镜头感，随便拍拍就上万播放", "effect": "appearance"},
            {"name": "写作才华", "desc": "文字是你最好的武器，笔下生花", "effect": "intelligence"},
            {"name": "强健体魄", "desc": "身体素质过硬，从不请病假", "effect": "health"},
            {"name": "搞笑天赋", "desc": "行走的段子手，有你在的地方从不缺笑声", "effect": "family"},
            {"name": "超级奶爸", "desc": "天生的育儿天赋，孩子王就是你", "effect": "family"},
            {"name": "节俭持家", "desc": "精打细算，每一分钱都花在刀刃上", "effect": "money"},
            {"name": "勤劳致富", "desc": "相信天道酬勤，用双手创造财富", "effect": "money"},
        ],
        "rare": [
            {"name": "过目不忘", "desc": "超乎常人的记忆力，看一遍就忘不掉", "effect": "intelligence"},
            {"name": "技术天才", "desc": "对技术有着极高的天赋，代码如诗", "effect": "intelligence"},
            {"name": "商业头脑", "desc": "敏锐的商业嗅觉，总能嗅到商机", "effect": "wealth"},
            {"name": "社交达人", "desc": "天生的社交魅力，谁见了你都舒服", "effect": "family"},
            {"name": "领袖气质", "desc": "天生就能让人追随，团队核心就是你", "effect": "family"},
            {"name": "运动健将", "desc": "身体协调性极强，什么运动都能快速上手", "effect": "health"},
            {"name": "语言天才", "desc": "轻松掌握多种语言，走遍世界不愁", "effect": "intelligence"},
            {"name": "投资眼光", "desc": "精准的投资直觉，买什么涨什么", "effect": "wealth"},
            {"name": "医学天赋", "desc": "对医学有天然的理解力，天生的好医生", "effect": "health"},
            {"name": "音乐细胞", "desc": "音乐天赋过人，听一遍就能弹出旋律", "effect": "intelligence"},
            {"name": "天生丽质", "desc": "颜值即是正义，走到哪都是焦点", "effect": "appearance"},
            {"name": "赌运亨通", "desc": "运气总站在你这边，逢赌必赢", "effect": "wealth"},
            {"name": "人间清醒", "desc": "看透本质的能力，从不被表象迷惑", "effect": "intelligence"},
            {"name": "社交牛人", "desc": "社交场上的王者，逢场作戏无人能及", "effect": "family"},
            {"name": "人见人爱", "desc": "天生的亲和力，男女老少通吃", "effect": "appearance"},
            {"name": "理财达人", "desc": "精通各种理财方式，让钱生钱", "effect": "money"},
            {"name": "创业天赋", "desc": "天生的创业者，总能发现商机", "effect": "money"},
        ],
        "epic": [
            {"name": "天生首富命", "desc": "命里带财，注定大富大贵，财神转世", "effect": "wealth"},
            {"name": "命运之子", "desc": "命运的宠儿，逢凶化吉，遇难呈祥", "effect": "family"},
            {"name": "逆天改命", "desc": "不屈服于命运，可逆转乾坤，逆天而行", "effect": "intelligence"},
            {"name": "天选之人", "desc": "冥冥之中自有天意眷顾，万事顺遂", "effect": "family"},
            {"name": "时代传奇", "desc": "注定成为这个时代的传奇，名留青史", "effect": "intelligence"},
            {"name": "百年一遇", "desc": "百年难遇的绝世天才，举世瞩目", "effect": "intelligence"},
            {"name": "天生赢家", "desc": "做什么都能成功，人生开了简单模式", "effect": "wealth"},
            {"name": "转世重修", "desc": "前世记忆觉醒，今生再续辉煌", "effect": "intelligence"},
            {"name": "开挂人生", "desc": "人生如同开了外挂，处处是捷径", "effect": "wealth"},
            {"name": "逆天颜值", "desc": "容颜绝世，倾国倾城，万中无一", "effect": "appearance"},
            {"name": "天生王骨", "desc": "天生就是当领导的命，注定位极人臣", "effect": "family"},
            {"name": "天命所归", "desc": "万事万物皆为你铺路，宇宙都在帮你", "effect": "family"},
            {"name": "金手指", "desc": "点石成金的能力，触碰的一切都会增值", "effect": "wealth"},
            {"name": "逆天悟性", "desc": "举一反三，触类旁通，学什么都秒懂", "effect": "intelligence"},
            {"name": "绝世才华", "desc": "才华横溢，无人能及，万古流芳", "effect": "intelligence"},
            {"name": "财富之神", "desc": "财神爷转世，财富如流水般涌来", "effect": "money"},
            {"name": "商业帝国", "desc": "注定建立商业帝国，富可敌国", "effect": "money"},
        ],
    },
    "xianxia": {
        "common": [
            {"name": "灵根初显", "desc": "灵根资质初显，比同龄人更早踏入修仙之路", "effect": "intelligence"},
            {"name": "剑心通明", "desc": "对剑道有天然的领悟力，练剑事半功倍", "effect": "strength"},
            {"name": "灵药直觉", "desc": "天生能辨别灵药，采药从未失手", "effect": "health"},
            {"name": "悟性不凡", "desc": "参悟功法的速度比同辈快上三分", "effect": "intelligence"},
            {"name": "灵兽亲和", "desc": "灵兽对你格外亲近，驯兽事半功倍", "effect": "luck"},
            {"name": "强健体魄", "desc": "肉身比同辈强壮，扛得住高强度修炼", "effect": "health"},
            {"name": "灵识敏锐", "desc": "灵识范围比同辈远出数丈，危机提前感知", "effect": "intelligence"},
            {"name": "阵法天赋", "desc": "对阵法有天然的感知力，布阵速度更快", "effect": "intelligence"},
            {"name": "道心稳固", "desc": "修行路上心魔难侵，根基格外扎实", "effect": "health"},
            {"name": "炼丹手感", "desc": "火候掌控精准，炼丹成色总比别人好", "effect": "intelligence"},
            {"name": "御风之体", "desc": "身轻如燕，御剑飞行比别人快上一筹", "effect": "strength"},
            {"name": "福运随身", "desc": "出门采药总能遇到灵草，运气不错", "effect": "luck"},
        ],
        "rare": [
            {"name": "天灵根", "desc": "修仙界万年难遇的天灵根，修炼速度是常人的数倍", "effect": "intelligence"},
            {"name": "剑骨", "desc": "天生剑骨，剑道一途无往不利", "effect": "strength"},
            {"name": "混沌体质", "desc": "体内蕴含混沌之力，肉身强横无比", "effect": "health"},
            {"name": "前世记忆", "desc": "前世修为碎片觉醒，起点比旁人高出数个境界", "effect": "intelligence"},
            {"name": "丹道奇才", "desc": "天生的炼丹天赋，丹成率极高", "effect": "intelligence"},
            {"name": "先天道体", "desc": "与天道法则天然契合，突破几乎无瓶颈", "effect": "intelligence"},
            {"name": "灵脉之子", "desc": "身处灵脉之上修炼，灵力吸收效率翻倍", "effect": "health"},
            {"name": "龙骨凤血", "desc": "体内流淌龙凤血脉，战力远超同阶", "effect": "strength"},
            {"name": "通灵之体", "desc": "与天地灵气沟通无碍，修炼时如鱼得水", "effect": "luck"},
            {"name": "神识超群", "desc": "神识范围远超同辈，战斗中先机尽占", "effect": "intelligence"},
        ],
        "epic": [
            {"name": "不死不灭", "desc": "肉身不灭，神魂不散，纵使粉身碎骨亦可重生", "effect": "health"},
            {"name": "天道宠儿", "desc": "天道眷顾，天劫降临时雷劫化为己用", "effect": "luck"},
            {"name": "万法归一", "desc": "天下万法皆可一念通悟，修为增长速度骇人", "effect": "intelligence"},
            {"name": "鸿蒙圣体", "desc": "开天辟地级别的体质，修炼任何功法皆为大乘", "effect": "health"},
            {"name": "星辰之主", "desc": "可引星辰之力为己用，举手投足间星辰坠落", "effect": "strength"},
            {"name": "大道之子", "desc": "大道法则主动亲近，悟道速度是常人的百倍", "effect": "intelligence"},
            {"name": "逆天战体", "desc": "战意越强实力越强，越级战斗如同吃饭喝水", "effect": "strength"},
            {"name": "造化之主", "desc": "夺天地造化，点石成金，化腐朽为神奇", "effect": "luck"},
        ],
    },
    "bazi": {
        "common": [
            {"name": "文昌暗照", "desc": "文昌星暗照，学业运势不错，考试总比预想的好", "effect": "intelligence"},
            {"name": "食神生财", "desc": "食神生财格，靠才华赚钱，收入稳定", "effect": "wealth"},
            {"name": "印星护身", "desc": "印星护命，长辈缘好，遇事有人帮", "effect": "family"},
            {"name": "比肩助力", "desc": "比肩入命，朋友运旺，同行者众", "effect": "family"},
            {"name": "正官得位", "desc": "正官得位，仕途顺遂，升迁有望", "effect": "wealth"},
            {"name": "偏财小旺", "desc": "偏财运不差，时不时有些意外之财", "effect": "wealth"},
            {"name": "禄神随身", "desc": "禄神入命，衣食无忧，生活安稳", "effect": "health"},
            {"name": "天德合", "desc": "天德合入命，逢凶化吉，小人远离", "effect": "luck"},
            {"name": "月德贵人", "desc": "月德贵人照命，遇事多逢贵人相助", "effect": "family"},
            {"name": "红鸾微动", "desc": "红鸾星微动，桃花运尚可，异性缘不错", "effect": "appearance"},
        ],
        "rare": [
            {"name": "天乙贵人", "desc": "命带天乙贵人，大灾大难自有贵人化解", "effect": "family"},
            {"name": "文昌星照", "desc": "文昌星正照命宫，文思泉涌，学业冠绝一方", "effect": "intelligence"},
            {"name": "紫微照命", "desc": "紫微帝星照命，天生领袖气质，众人追随", "effect": "family"},
            {"name": "太极贵人", "desc": "太极贵人入命，悟性超群，玄学天赋极高", "effect": "intelligence"},
            {"name": "将星入命", "desc": "将星入命宫，统帅之才，号令四方", "effect": "wealth"},
            {"name": "金舆贵人", "desc": "金舆贵人照命，出行遇贵，车马丰足", "effect": "wealth"},
            {"name": "天厨食禄", "desc": "天厨食禄入命，一生锦衣玉食，口福极佳", "effect": "health"},
            {"name": "驿马带财", "desc": "驿马星动且带财，走动中得财，出门遇喜", "effect": "wealth"},
            {"name": "华盖护身", "desc": "华盖星护命，才艺超群，独树一帜", "effect": "intelligence"},
        ],
        "epic": [
            {"name": "九五至尊", "desc": "命格至尊，天命所归，位极人臣不在话下", "effect": "family"},
            {"name": "三奇贵人", "desc": "三奇贵人齐聚命宫，万人仰望，福泽深厚", "effect": "intelligence"},
            {"name": "龙德星照", "desc": "龙德星正照，一生命运亨通，万事大吉", "effect": "luck"},
            {"name": "天福临命", "desc": "天福星临命，福报深厚，一生无灾无难", "effect": "health"},
            {"name": "禄马交驰", "desc": "禄马交驰大贵格，财官双美，名利双收", "effect": "wealth"},
            {"name": "五星朝斗", "desc": "五星朝斗大贵格，命格之高百年难遇", "effect": "family"},
        ],
    },
}

NEGATIVE_TALENTS = {
    "modern": {
        "common": [
            {"name": "拖延症", "desc": "什么事都想拖到明天，执行力几乎为零", "effect": "intelligence", "negative": True},
            {"name": "玻璃心", "desc": "受不了任何批评，一碰就碎", "effect": "family", "negative": True},
            {"name": "三分钟热度", "desc": "什么都想学，什么都没学成", "effect": "intelligence", "negative": True},
            {"name": "月光族体质", "desc": "钱在口袋里待不过三天", "effect": "wealth", "negative": True},
            {"name": "社交恐惧", "desc": "跟陌生人说话就手心出汗", "effect": "appearance", "negative": True},
            {"name": "体弱多病", "desc": "三天两头感冒，医院常客", "effect": "health", "negative": True},
            {"name": "路痴", "desc": "出门就迷路，导航也救不了", "effect": "intelligence", "negative": True},
            {"name": "手残党", "desc": "动手能力为零，干啥啥不行", "effect": "intelligence", "negative": True},
            {"name": "赖床成瘾", "desc": "闹钟响十遍也起不来", "effect": "health", "negative": True},
            {"name": "嘴笨", "desc": "明明想夸人，开口就变成骂人", "effect": "family", "negative": True},
        ],
        "rare": [
            {"name": "赌徒心理", "desc": "赢了还想赢，输了想翻本", "effect": "wealth", "negative": True},
            {"name": "桃花劫", "desc": "遇到的总是渣男/渣女", "effect": "family", "negative": True},
            {"name": "倒霉体质", "desc": "喝水都能塞牙缝，运气差到离谱", "effect": "health", "negative": True},
            {"name": "颜控晚期", "desc": "只看脸，经常被表面迷惑吃大亏", "effect": "family", "negative": True},
            {"name": "讨好型人格", "desc": "从不敢拒绝别人，活成了老好人", "effect": "family", "negative": True},
            {"name": "失眠症", "desc": "每天凌晨三点还睁着眼，精神状态极差", "effect": "health", "negative": True},
            {"name": "社畜命", "desc": "天生的加班命，到哪都是最累的那个", "effect": "health", "negative": True},
            {"name": "散财童子", "desc": "赚多少花多少，存款永远为零", "effect": "wealth", "negative": True},
            {"name": "烂桃花体质", "desc": "桃花很旺，但全是烂的", "effect": "family", "negative": True},
            {"name": "选择恐惧", "desc": "做什么选择都后悔，错过无数机会", "effect": "wealth", "negative": True},
        ],
        "epic": [
            {"name": "天煞孤星", "desc": "与你有缘者皆遭厄运，注定孤独终老", "effect": "family", "negative": True},
            {"name": "诅咒之体", "desc": "做什么都事倍功半，命运处处与你作对", "effect": "intelligence", "negative": True},
            {"name": "破财命格", "desc": "命中无财库，赚再多也留不住", "effect": "wealth", "negative": True},
            {"name": "短命之相", "desc": "命理显示寿元不长，需格外珍惜每一天", "effect": "health", "negative": True},
            {"name": "六亲缘薄", "desc": "与亲人缘分极浅，注定漂泊异乡", "effect": "family", "negative": True},
        ],
    },
    "xianxia": {
        "common": [
            {"name": "经脉堵塞", "desc": "灵力运行受阻，修炼比别人慢三倍", "effect": "intelligence", "negative": True},
            {"name": "体寒畏冷", "desc": "畏寒怕冷，冬季修炼几乎停滞", "effect": "health", "negative": True},
            {"name": "资质平庸", "desc": "悟性平平，别人一遍会的你要练十遍", "effect": "intelligence", "negative": True},
            {"name": "灵气过敏", "desc": "灵气浓度一高就头晕，限制修炼效率", "effect": "strength", "negative": True},
            {"name": "记忆衰退", "desc": "刚学的心法转头就忘", "effect": "intelligence", "negative": True},
            {"name": "体质虚弱", "desc": "肉身孱弱，扛不住高强度修炼", "effect": "health", "negative": True},
            {"name": "五音不全", "desc": "无法驾驭音律类法术", "effect": "luck", "negative": True},
            {"name": "夜盲", "desc": "夜间视力极差，无法夜间修炼", "effect": "luck", "negative": True},
        ],
        "rare": [
            {"name": "走火入魔", "desc": "修炼时容易失控，暗伤经脉", "effect": "health", "negative": True},
            {"name": "心魔种子", "desc": "修炼越深，心魔越强，时时受其侵扰", "effect": "health", "negative": True},
            {"name": "五行相克", "desc": "五行属性互相排斥，功法难以精进", "effect": "strength", "negative": True},
            {"name": "灵根暗伤", "desc": "灵根有隐患，突破境界时容易反噬", "effect": "intelligence", "negative": True},
            {"name": "妖魔窥视", "desc": "总被低阶妖兽盯上，不得安宁", "effect": "luck", "negative": True},
            {"name": "道心蒙尘", "desc": "每隔数年道心动摇，修为倒退", "effect": "intelligence", "negative": True},
            {"name": "因果缠身", "desc": "前世因果未了，厄运如影随形", "effect": "luck", "negative": True},
        ],
        "epic": [
            {"name": "天煞孤星", "desc": "命带天煞，亲近之人皆遭横祸", "effect": "luck", "negative": True},
            {"name": "道基崩碎", "desc": "道基有裂痕，修为随时可能崩塌", "effect": "health", "negative": True},
            {"name": "万劫不复", "desc": "每渡一次劫，根基就损一分", "effect": "strength", "negative": True},
            {"name": "宿命之敌", "desc": "命中注定有一个无法战胜的对手", "effect": "luck", "negative": True},
            {"name": "魔血觉醒", "desc": "体内流淌魔血，正道功法难以修炼", "effect": "intelligence", "negative": True},
        ],
    },
    "bazi": {
        "common": [
            {"name": "劫财星动", "desc": "财运总被截走，辛苦赚来一场空", "effect": "wealth", "negative": True},
            {"name": "伤官见官", "desc": "性格叛逆，容易与权威发生冲突", "effect": "family", "negative": True},
            {"name": "桃花带煞", "desc": "感情波折不断，烂桃花纠缠不清", "effect": "appearance", "negative": True},
            {"name": "食神受制", "desc": "才华被压抑，做事总是差临门一脚", "effect": "intelligence", "negative": True},
            {"name": "孤辰入命", "desc": "独来独往的命格，人缘不佳", "effect": "family", "negative": True},
            {"name": "亡神纠缠", "desc": "小灾不断，意外频发", "effect": "health", "negative": True},
            {"name": "破军星照", "desc": "做事容易冲动，事后后悔", "effect": "wealth", "negative": True},
            {"name": "丧门星临", "desc": "近期运势低迷，诸事不顺", "effect": "luck", "negative": True},
        ],
        "rare": [
            {"name": "七杀攻身", "desc": "小人暗害，压力巨大，举步维艰", "effect": "family", "negative": True},
            {"name": "枭神夺食", "desc": "才华被彻底封印，怀才不遇", "effect": "intelligence", "negative": True},
            {"name": "羊刃冲破", "desc": "命中带刀，血光之灾在所难免", "effect": "health", "negative": True},
            {"name": "天狗食禄", "desc": "禄星被食，到手的财运总能溜走", "effect": "wealth", "negative": True},
            {"name": "寡宿守命", "desc": "命带孤寡，婚姻之路坎坷", "effect": "family", "negative": True},
            {"name": "灾煞入宫", "desc": "灾祸连连，需要处处小心", "effect": "health", "negative": True},
        ],
        "epic": [
            {"name": "十恶大败", "desc": "命中最凶之格，事事难成，处处碰壁", "effect": "wealth", "negative": True},
            {"name": "天罗地网", "desc": "命运如牢笼，挣扎只会越陷越深", "effect": "luck", "negative": True},
            {"name": "五鬼闹判", "desc": "五鬼缠身，家宅不宁，事业崩塌", "effect": "family", "negative": True},
            {"name": "命犯太岁", "desc": "太岁当头坐，无喜恐有祸", "effect": "health", "negative": True},
            {"name": "六亲刑克", "desc": "克父克母克妻克子，六亲缘尽", "effect": "family", "negative": True},
        ],
    },
}

TALENT_EVENTS = {
    "modern": {
        "过目不忘": [
            {"age": [6, 7, 8, 9, 10], "text": "凭借过目不忘的天赋，你轻松背下了整篇课文，老师当众表扬了你。", "attr": {"intelligence": 1}},
            {"age": [16, 17, 18], "text": "过目不忘的能力让你在考试中如鱼得水，复习效率是别人的三倍。", "attr": {"intelligence": 1}},
        ],
        "商业头脑": [
            {"age": [10, 11, 12], "text": "你用零花钱在学校做起了小买卖，一个学期赚了好几十块。", "attr": {"wealth": 1}},
            {"age": [22, 24, 26], "text": "凭借敏锐的商业嗅觉，你发现了一个市场空白，准备大干一场。", "attr": {"wealth": 1}},
        ],
        "运动健将": [
            {"age": [8, 9, 10, 11], "text": "在校运会上你一举拿了三个第一，成了学校的体育明星。", "attr": {"health": 1}},
            {"age": [16, 17, 18], "text": "被选入校队，每天高强度训练让你的身体素质更上一层楼。", "attr": {"health": 1}},
        ],
        "天生丽质": [
            {"age": [14, 15, 16], "text": "随着年龄增长，你的颜值优势越来越明显，走到哪都是焦点。", "attr": {"appearance": 1}},
            {"age": [20, 22, 24], "text": "有人建议你去当模特，你的照片在朋友圈里总是获赞最多的。", "attr": {"appearance": 1}},
        ],
        "社交达人": [
            {"age": [10, 11, 12], "text": "你轻松成为了班里的核心人物，谁有什么事都愿意找你聊。", "attr": {"family": 1}},
            {"age": [25, 27, 29], "text": "你的人脉圈子越来越大，各行各业的朋友都有。", "attr": {"family": 1}},
        ],
        "投资眼光": [
            {"age": [20, 22, 24], "text": "第一次尝试投资基金就赚了一笔，你觉得找到了适合自己的路。", "attr": {"wealth": 1}},
            {"age": [30, 32, 34], "text": "一次精准的投资判断让你小赚了一笔，同事们纷纷来取经。", "attr": {"wealth": 1}},
        ],
        "天生首富命": [
            {"age": [7, 8, 9], "text": "小时候家里意外获得一笔拆迁款，生活条件突然好了很多。", "attr": {"wealth": 2}},
            {"age": [25, 28, 30], "text": "你无意间参与的创业项目突然爆火，身价一夜暴涨。", "attr": {"wealth": 2}},
            {"age": [45, 50, 55], "text": "多年积累的财富让你登上了本地富豪榜，媒体争相采访。", "attr": {"wealth": 1}},
        ],
        "命运之子": [
            {"age": [5, 6, 7], "text": "一次意外中你毫发无伤，大人们都说这孩子命大。", "attr": {}},
            {"age": [20, 22, 24], "text": "在最绝望的时候，一个意想不到的机会从天而降，扭转了局面。", "attr": {"family": 1}},
        ],
        "逆天改命": [
            {"age": [15, 16, 17], "text": "面对看似无法改变的困境，你凭着一股不服输的劲硬是闯出了一条路。", "attr": {"intelligence": 1}},
            {"age": [35, 38, 40], "text": "所有人都说你完了，但你硬是逆风翻盘，打了一个漂亮的翻身仗。", "attr": {"intelligence": 1, "wealth": 1}},
        ],
        "逆天颜值": [
            {"age": [13, 14, 15], "text": "青春期你的颜值开始暴击，走在路上经常被搭讪。", "attr": {"appearance": 2}},
            {"age": [20, 22, 24], "text": "你的容貌堪比明星，有人甚至以为你是哪个偶像团体出身的。", "attr": {"appearance": 1}},
        ],
        "金手指": [
            {"age": [18, 20, 22], "text": "你随便尝试的第一个项目就赚到了第一桶金，仿佛一切都是注定的。", "attr": {"wealth": 2}},
            {"age": [35, 38, 40], "text": "你投资的每一家公司都在增值，别人都叫你\u201c点金手\u201d。", "attr": {"wealth": 1}},
        ],
        "开挂人生": [
            {"age": [12, 13, 14], "text": "考试蒙的题全对，老师怀疑你作弊，但监考证明你是清白的。", "attr": {"intelligence": 1}},
            {"age": [25, 27, 29], "text": "工作中遇到的每个难题都能轻松化解，仿佛有人在暗中帮你。", "attr": {"wealth": 1}},
        ],
    },
    "xianxia": {
        "天灵根": [
            {"age": [6, 7, 8], "text": "天灵根的资质让宗门长老亲自来考察，当场收你为关门弟子。", "attr": {"intelligence": 1}},
            {"age": [15, 16, 17], "text": "同辈弟子还在苦苦修炼，你已经轻松突破到了新的境界。", "attr": {"intelligence": 1}},
        ],
        "剑骨": [
            {"age": [8, 9, 10], "text": "第一次握剑就引动剑气，剑道长老看你的眼神都变了。", "attr": {"strength": 1}},
            {"age": [18, 20, 22], "text": "你的一剑已经能劈开山石，宗门上下都议论纷纷。", "attr": {"strength": 1}},
        ],
        "混沌体质": [
            {"age": [5, 6, 7], "text": "你体内沉睡的混沌之力初次觉醒，方圆百里的灵气朝你涌来。", "attr": {"health": 2}},
            {"age": [25, 28, 30], "text": "混沌体质彻底觉醒，你的肉身变得几乎不可摧毁。", "attr": {"health": 2}},
        ],
        "前世记忆": [
            {"age": [3, 4, 5], "text": "梦中浮现前世的画面，你莫名其妙学会了一门失传的功法。", "attr": {"intelligence": 1}},
            {"age": [20, 22, 24], "text": "前世记忆逐渐完整，你回忆起了一段惊天动地的过往。", "attr": {"intelligence": 1}},
        ],
        "不死不灭": [
            {"age": [10, 12, 14], "text": "一次历练中受了致命伤，却在一夜之间完全恢复，连你自己都吓了一跳。", "attr": {"health": 2}},
            {"age": [40, 45, 50], "text": "同辈修士都已老去，你的容貌却毫无变化，寿元似乎无穷无尽。", "attr": {"health": 1}},
        ],
        "天道宠儿": [
            {"age": [8, 9, 10], "text": "修炼时天空出现异象，一道金光直直落在你身上，灵力暴涨。", "attr": {"luck": 2}},
            {"age": [30, 35, 38], "text": "你每到一处宝地，天地机缘便主动向你靠拢。", "attr": {"luck": 1}},
        ],
    },
    "bazi": {
        "天乙贵人": [
            {"age": [10, 12, 14], "text": "天乙贵人入命，一位德高望重的长辈主动提携你，给你指明了方向。", "attr": {"family": 1}},
            {"age": [25, 28, 30], "text": "事业低谷时，命中贵人现身，一番话让你豁然开朗。", "attr": {"family": 1}},
        ],
        "文昌星照": [
            {"age": [8, 9, 10], "text": "文昌星照命，今年学业运势极旺，作文竞赛拿了一等奖。", "attr": {"intelligence": 1}},
            {"age": [16, 17, 18], "text": "文昌星再次发力，高考超常发挥，考出了远超平时的成绩。", "attr": {"intelligence": 1}},
        ],
        "紫微照命": [
            {"age": [15, 16, 17], "text": "紫微帝星照命，你在同龄人中脱颖而出，被选为学生代表。", "attr": {"family": 1}},
            {"age": [30, 32, 34], "text": "帝星力量显现，你被提拔到了一个重要的位置。", "attr": {"family": 1, "wealth": 1}},
        ],
        "九五至尊": [
            {"age": [20, 22, 24], "text": "命格至尊开始显露，无论在哪里你总能成为核心人物。", "attr": {"family": 2}},
            {"age": [40, 42, 44], "text": "九五之命完全觉醒，你的事业达到了常人难以企及的高度。", "attr": {"family": 1, "wealth": 1}},
        ],
        "三奇贵人": [
            {"age": [12, 14, 16], "text": "三奇齐聚，你在某个领域展现出了惊人的天赋，令专家刮目相看。", "attr": {"intelligence": 1}},
            {"age": [28, 30, 32], "text": "三奇贵人的力量再次爆发，你做出了一个改变命运的决定。", "attr": {"intelligence": 1}},
        ],
    },
}

PLAIN_EVENTS = {
    "modern": [
        {"age": [1, 2, 3], "text": "学会了走路，在家里到处乱跑，摔了好几跤但乐此不疲。", "attr": {"health": 1}},
        {"age": [1, 2, 3], "text": "夜里经常哭闹，爸妈轮流哄你，家里的黑眼圈越来越重。", "attr": {"family": -1}},
        {"age": [1, 2, 3], "text": "第一次叫出\"妈妈\"，全家人高兴得不得了。", "attr": {"family": 1}},
        {"age": [1, 2, 3], "text": "学会了用勺子自己吃饭，虽然掉了一半但很有成就感。", "attr": {}},
        {"age": [1, 2, 3], "text": "邻居家的小朋友来家里做客，你们一起玩积木。", "attr": {}},
        {"age": [2, 3, 4], "text": "对家里的猫特别感兴趣，每天追着它满屋跑。", "attr": {"health": 1}},
        {"age": [2, 3, 4], "text": "生了一场小感冒，在医院住了一周，打针哭得撕心裂肺。", "attr": {"health": -1}},
        {"age": [2, 3, 4], "text": "跟着动画片学会了几个简单的词，天天嘴里念叨着。", "attr": {"intelligence": 1}},
        {"age": [2, 3, 4], "text": "第一次去公园玩滑梯，爬上去又滑下来，乐此不疲。", "attr": {"health": 1}},
        {"age": [3, 4, 5], "text": "上了幼儿园，第一天哭着不肯松手，后来却不愿回家了。", "attr": {}, "requires": ["in_school"]},
        {"age": [3, 4, 5], "text": "在幼儿园交到了第一个好朋友，两个人形影不离。", "attr": {"family": 1}, "requires": ["in_school"]},
        {"age": [3, 4, 5], "text": "学会了唱几首儿歌，在家里唱给爸妈听，他们都鼓掌。", "attr": {}},
        {"age": [3, 4, 5], "text": "过年收到了好多压岁钱，虽然都被妈妈\"代管\"了。", "attr": {}},
        {"age": [4, 5, 6], "text": "学会了骑带辅助轮的小自行车，开心得满小区骑。", "attr": {"health": 1}},
        {"age": [4, 5, 6], "text": "偷偷把爸爸的剃须泡沫挤了一地，被罚站了十分钟。", "attr": {}},
        {"age": [4, 5, 6], "text": "开始对数字感兴趣，能从1数到100了，逢人就数。", "attr": {"intelligence": 1}},
        {"age": [4, 5, 6], "text": "和邻居家的小朋友打架了，最后两个人又和好了。", "attr": {}},
        {"age": [5, 6, 7], "text": "第一次去动物园，看到长颈鹿兴奋得尖叫。", "attr": {}},
        {"age": [5, 6, 7], "text": "开始对画画产生兴趣，家里的墙上到处是你的\"杰作\"。", "attr": {"intelligence": 1}},
        {"age": [5, 6, 7], "text": "换牙了，说话漏风，被小伙伴笑了好一阵。", "attr": {}},
        {"age": [5, 6, 7], "text": "过生日收到了梦寐以求的玩具，开心了一整天。", "attr": {}},
        {"age": [6, 7, 8], "text": "上小学了，背上新书包觉得自己是大人了。", "attr": {}, "requires": ["in_school"]},
        {"age": [6, 7, 8], "text": "在班级里当上了小组长，第一次感受到被信任的责任感。", "attr": {"intelligence": 1}, "requires": ["in_school"]},
        {"age": [6, 7, 8], "text": "课间和同学们玩跳房子，玩得不亦乐乎。", "attr": {"health": 1}},
        {"age": [6, 7, 8], "text": "被老师表扬了作业写得好，回家跟爸妈炫耀。", "attr": {"intelligence": 1}, "requires": ["in_school"]},
        {"age": [7, 8, 9], "text": "和同学比谁跑得快，虽然没赢但发现自己很能跑。", "attr": {"health": 1}, "requires": ["in_school"]},
        {"age": [7, 8, 9], "text": "考试得了双百，爸妈奖励了一顿麦当劳，开心了一整天。", "attr": {"intelligence": 1}, "requires": ["in_school"]},
        {"age": [7, 8, 9], "text": "在学校被同学取了个外号，起初很生气后来也习惯了。", "attr": {}},
        {"age": [7, 8, 9], "text": "第一次参加学校的升旗仪式，觉得特别庄严。", "attr": {}, "requires": ["in_school"]},
        {"age": [8, 9, 10], "text": "开始学游泳，呛了几次水后终于学会了蛙泳。", "attr": {"health": 1}},
        {"age": [8, 9, 10], "text": "养了一只小仓鼠，每天放学第一件事就是去看它。", "attr": {}},
        {"age": [8, 9, 10], "text": "在学校运动会接力赛上掉了棒，但队友没有怪你。", "attr": {}, "requires": ["in_school"]},
        {"age": [8, 9, 10], "text": "周末跟爸妈去爬山，虽然累但到山顶时觉得一切都值了。", "attr": {"health": 1}},
        {"age": [9, 10, 11], "text": "在班级文艺汇演上表演了一个节目，台下掌声雷动。", "attr": {"appearance": 1}, "requires": ["in_school"]},
        {"age": [9, 10, 11], "text": "迷上了看课外书，躲在被子底下打着手电筒看到半夜。", "attr": {"intelligence": 1}},
        {"age": [9, 10, 11], "text": "和好朋友闹翻了，冷战了三天后和好如初。", "attr": {}},
        {"age": [9, 10, 11], "text": "开始学一门乐器，虽然指法还不熟练但每天坚持练习。", "attr": {"intelligence": 1}},
        {"age": [10, 11, 12], "text": "参加了学校运动会，虽然没有获奖但跑完了全程。", "attr": {"health": 1}, "requires": ["in_school"]},
        {"age": [10, 11, 12], "text": "跟爸妈学会了做简单的菜，第一次炒蛋炒饭虽然糊了但很有成就感。", "attr": {}},
        {"age": [10, 11, 12], "text": "期中考试进步了好几个名次，自信心大增。", "attr": {"intelligence": 1}, "requires": ["in_school"]},
        {"age": [10, 11, 12], "text": "暑假回乡下奶奶家，摘了西瓜钓了鱼，无忧无虑。", "attr": {}},
        {"age": [11, 12, 13], "text": "小学毕业了，和最好的朋友在校门口拍了张合影，约定初中还要联系。", "attr": {}, "requires": ["in_school"]},
        {"age": [11, 12, 13], "text": "开始有了零花钱的概念，学会了精打细算。", "attr": {}},
        {"age": [11, 12, 13], "text": "迷上了某个明星，房间里贴满了海报。", "attr": {}},
        {"age": [11, 12, 13], "text": "学会了骑自行车，终于可以自己上学了。", "attr": {"health": 1}},
        {"age": [13, 14, 15], "text": "进入青春期，突然长高了一大截，鞋码半年换了两双。", "attr": {"health": 1}},
        {"age": [13, 14, 15], "text": "开始有了自己的审美，偷偷攒零花钱买了一件自己选的衣服。", "attr": {"appearance": 1}},
        {"age": [13, 14, 15], "text": "数学变得难了起来，偶尔需要加班加点才能跟上。", "attr": {"intelligence": 1}},
        {"age": [13, 14, 15], "text": "在班级里交了几个新朋友，放学后一起打游戏。", "attr": {}},
        {"age": [14, 15, 16], "text": "暗恋隔壁班的一个同学，上课的时候偷偷往那个方向看。", "attr": {}},
        {"age": [14, 15, 16], "text": "在学校篮球赛中投进了关键一球，全班同学冲上来庆祝。", "attr": {"health": 1}, "requires": ["in_school"]},
        {"age": [14, 15, 16], "text": "第一次通宵看小说，第二天上课打瞌睡被老师点名。", "attr": {"health": -1}},
        {"age": [14, 15, 16], "text": "开始有了自己的想法，和父母偶尔会因为小事争执。", "attr": {"family": -1}},
        {"age": [16, 17, 18], "text": "为了高考拼命刷题，每天只睡五六个小时，体重掉了十斤。", "attr": {"health": -1, "intelligence": 1}, "requires": ["in_school"]},
        {"age": [16, 17, 18], "text": "终于熬过了高考，和同学们在KTV唱了一整晚。", "attr": {}, "requires": ["in_school"]},
        {"age": [16, 17, 18], "text": "拿到了驾照，虽然只敢在空地上开。", "attr": {}},
        {"age": [16, 17, 18], "text": "高考前的模拟考成绩不太理想，压力很大。", "attr": {"health": -1}, "requires": ["in_school"]},
        {"age": [19, 20, 21], "text": "大学第一年，被各种社团招新搞得眼花缭乱，报了三个。", "attr": {}, "requires": ["in_school"]},
        {"age": [19, 20, 21], "text": "第一次做兼职，虽然累但拿到工资的那一刻特别有成就感。", "attr": {"wealth": 1}},
        {"age": [19, 20, 21], "text": "宿舍生活开始适应了，和室友们相处得不错。", "attr": {"family": 1}},
        {"age": [19, 20, 21], "text": "熬夜追了一部剧，第二天翘了早课。", "attr": {"health": -1}},
        {"age": [20, 21, 22], "text": "在图书馆偶遇了一个志同道合的朋友，聊了一个下午。", "attr": {"intelligence": 1}, "requires": ["in_school"]},
        {"age": [20, 21, 22], "text": "跟室友学会了打篮球，每周固定去打球。", "attr": {"health": 1}},
        {"age": [20, 21, 22], "text": "选修了一门有趣的课，意外发现了新的兴趣方向。", "attr": {"intelligence": 1}},
        {"age": [20, 21, 22], "text": "开始注意穿搭，被同学说气质变好了。", "attr": {"appearance": 1}},
        {"age": [23, 24, 25], "text": "租了人生中第一间房子，虽然很小但终于有了自己的空间。", "attr": {"wealth": -1}, "requires": ["has_job"]},
        {"age": [23, 24, 25], "text": "加班到深夜，在公司楼下便利店买了一碗关东煮，边吃边想人生。", "attr": {"health": -1}, "requires": ["has_job"]},
        {"age": [23, 24, 25], "text": "开始学会独立处理生活中的琐事，感觉自己在成长。", "attr": {}},
        {"age": [23, 24, 25], "text": "周末一个人在家，煮了碗面追了部剧，享受独处时光。", "attr": {}},
        {"age": [25, 26, 27], "text": "开始学做饭，从只会煮泡面到能做三菜一汤，厨艺突飞猛进。", "attr": {"health": 1}},
        {"age": [25, 26, 27], "text": "工作渐入佳境，得到了上司的认可。", "attr": {"wealth": 1}, "requires": ["has_job"]},
        {"age": [25, 26, 27], "text": "周末约了朋友去爬山，虽然累但风景很美。", "attr": {"health": 1}},
        {"age": [25, 26, 27], "text": "学会了投资理财，开始每月定投基金。", "attr": {"wealth": 1}},
        {"age": [26, 27, 28], "text": "攒了一笔钱买了人生中第一辆车，虽然只是二手车但开着特别香。", "attr": {"wealth": -1}, "requires": ["has_job"]},
        {"age": [26, 27, 28], "text": "参加了同学聚会，发现大家变化都挺大的。", "attr": {}},
        {"age": [28, 30, 32], "text": "和几个老朋友聚了一次餐，发现大家都在被催婚。", "attr": {}},
        {"age": [28, 30, 32], "text": "工作中遇到了瓶颈，开始考虑要不要换个方向。", "attr": {}, "requires": ["has_job"]},
        {"age": [30, 32, 34], "text": "开始注重养生，保温杯里泡枸杞，每天早起跑步。", "attr": {"health": 1}},
        {"age": [30, 32, 34], "text": "换了一份新工作，虽然不安但充满期待。", "attr": {"wealth": 1}, "requires": ["has_job"]},
        {"age": [35, 36, 37], "text": "体检报告出来了，有几项指标亮了红灯，开始注意饮食。", "attr": {"health": -1}},
        {"age": [35, 36, 37], "text": "和家人一起去旅行，难得放松了几天。", "attr": {"family": 1}},
        {"age": [40, 42, 44], "text": "开始怀念年轻时候的日子，偶尔翻出老照片看看。", "attr": {}},
        {"age": [40, 42, 44], "text": "身体大不如前，开始定期去健身房。", "attr": {"health": 1}},
        {"age": [45, 48, 50], "text": "头发开始变白了，但心态反而比年轻时更平和。", "attr": {}},
        {"age": [45, 48, 50], "text": "和老同事聚餐，聊起了当年一起奋斗的日子。", "attr": {}},
        {"age": [50, 55, 58], "text": "学会了使用短视频平台，偶尔发发日常，竟然还有不少点赞。", "attr": {}},
        {"age": [50, 55, 58], "text": "开始规划退休生活，想着以后去哪里养老。", "attr": {}},
        {"age": [60, 65, 68], "text": "退休后每天早起打太极，身体反而比上班时还好。", "attr": {"health": 1}, "requires": ["retired"]},
        {"age": [60, 65, 68], "text": "开始学习书法，修身养性，日子过得很充实。", "attr": {}},
        {"age": [65, 70, 75], "text": "和老伴一起去了趟旅行，看了日出日落，觉得人生很满足。", "attr": {"family": 1}, "requires": ["married"]},
        {"age": [65, 70, 75], "text": "孙子会叫爷爷奶奶了，心里暖洋洋的。", "attr": {"family": 1}},
    ],
    "xianxia": [
        {"age": [1, 2, 3], "text": "你展现出了异于常人的灵觉，偶尔能看到空气中漂浮的灵气光点。", "attr": {"intelligence": 1}},
        {"age": [2, 3, 4], "text": "不小心触碰了后山的禁制，被一道灵光弹飞，却毫发无伤。", "attr": {"health": 1}},
        {"age": [3, 4, 5], "text": "村里来了一位云游道士，摸了摸你的头说\"骨骼清奇\"。", "attr": {}},
        {"age": [4, 5, 6], "text": "开始跟着村里的老药师辨认草药，记住了十几种常见灵药。", "attr": {"intelligence": 1}},
        {"age": [5, 6, 7], "text": "在后山捡到一块奇怪的石头，握在手心感觉温热。", "attr": {}},
        {"age": [6, 7, 8], "text": "第一次尝试打坐吐纳，竟然稀里糊涂进入了入定状态。", "attr": {"health": 1}},
        {"age": [7, 8, 9], "text": "村里同龄的孩子开始修炼基础功法，你也不甘落后。", "attr": {}},
        {"age": [8, 9, 10], "text": "在溪边练剑时不小心劈开了一块巨石，吓了自己一跳。", "attr": {"strength": 1}},
        {"age": [9, 10, 11], "text": "被选入外门弟子，住进了山上的弟子寮房。", "attr": {}},
        {"age": [10, 11, 12], "text": "第一次参加宗门小比，虽然第一轮就被淘汰，但学到了不少。", "attr": {}},
        {"age": [11, 12, 13], "text": "在藏经阁发现了一本残破的功法，上面的文字似乎在发光。", "attr": {"intelligence": 1}},
        {"age": [12, 13, 14], "text": "修炼突破了一个小境界，丹田中的灵力更加充沛了。", "attr": {"health": 1}},
        {"age": [13, 14, 15], "text": "在炼丹房帮忙打下手，虽然只负责看火，但学会了不少丹道知识。", "attr": {"intelligence": 1}},
        {"age": [14, 15, 16], "text": "宗门组织了一次历练，在密林中遇到了一头低阶妖兽，惊险逃脱。", "attr": {"strength": 1}},
        {"age": [15, 16, 17], "text": "终于炼出了第一件自己的法器，虽然品质不高，但意义非凡。", "attr": {}},
        {"age": [18, 20, 22], "text": "下山历练，在凡人城镇中见识了红尘百态。", "attr": {}},
        {"age": [20, 22, 24], "text": "在一处遗迹中获得了机缘，修为大进。", "attr": {"strength": 1, "intelligence": 1}},
        {"age": [25, 27, 29], "text": "与其他门派的弟子切磋，胜多负少，名声渐起。", "attr": {"strength": 1}},
        {"age": [30, 32, 34], "text": "闭关修炼了半年，出关时发现外面已经变了天。", "attr": {"health": 1}},
        {"age": [35, 37, 39], "text": "收了第一个弟子，看着对方认真修炼的样子想起了年轻时的自己。", "attr": {}},
        {"age": [40, 42, 44], "text": "在修炼中遇到了瓶颈，下山游历寻找突破契机。", "attr": {"intelligence": 1}},
        {"age": [50, 55, 58], "text": "修为深厚，已经能御剑飞行，遨游天际。", "attr": {}},
        {"age": [60, 65, 68], "text": "在宗门中的地位越来越高，被尊称为前辈。", "attr": {}},
        {"age": [70, 75, 80], "text": "开始感悟天道法则，对天地之道有了更深的理解。", "attr": {"intelligence": 1}},
    ],
    "bazi": [
        {"age": [1, 2, 3], "text": "流年天干地支相生，这一年体质渐强，很少生病。", "attr": {"health": 1}},
        {"age": [1, 2, 3], "text": "命中食神星动，你特别能吃，家里人都说这孩子好养活。", "attr": {"health": 1}},
        {"age": [2, 3, 4], "text": "正官星照命，这一年开始懂规矩，爸妈说你突然变得乖巧了。", "attr": {}},
        {"age": [3, 4, 5], "text": "印星发力，你展现出了超乎同龄人的聪慧，记忆力特别好。", "attr": {"intelligence": 1}},
        {"age": [4, 5, 6], "text": "比劫星旺，你和邻居家的孩子成了形影不离的玩伴。", "attr": {}},
        {"age": [5, 6, 7], "text": "文昌星入命宫，开始对文字和数字感兴趣，学东西很快。", "attr": {"intelligence": 1}},
        {"age": [6, 7, 8], "text": "流年偏财星动，过年收到了比往年更多的压岁钱。", "attr": {"wealth": 1}},
        {"age": [7, 8, 9], "text": "正印星当令，考试成绩名列前茅，老师频频表扬。", "attr": {"intelligence": 1}},
        {"age": [8, 9, 10], "text": "伤官见官，这一年特别叛逆，和父母顶嘴的次数创了新高。", "attr": {"family": -1}},
        {"age": [9, 10, 11], "text": "食神生财，你在学校的一次比赛中获得了奖励。", "attr": {"wealth": 1}},
        {"age": [10, 11, 12], "text": "七杀被制，克服了一个长期困扰你的难题，信心大增。", "attr": {"intelligence": 1}},
        {"age": [12, 13, 14], "text": "桃花星初现，你开始注意自己的外表，每天早上照镜子的时间变长了。", "attr": {"appearance": 1}},
        {"age": [14, 15, 16], "text": "正官合身，遇到了一位对你影响深远的老师。", "attr": {"intelligence": 1}},
        {"age": [16, 17, 18], "text": "大运交脱，十年一转运，这一年充满了变数和机遇。", "attr": {}},
        {"age": [19, 20, 21], "text": "正财星旺，找到了一份不错的兼职，开始有了自己的收入。", "attr": {"wealth": 1}},
        {"age": [22, 24, 26], "text": "偏官星透干，在工作中遇到了一个强有力的竞争对手。", "attr": {}},
        {"age": [25, 27, 29], "text": "正印星再次发力，进修学习让你的能力上了一个台阶。", "attr": {"intelligence": 1}},
        {"age": [30, 32, 34], "text": "财星破印，因为忙于事业忽略了家人，关系有些紧张。", "attr": {"family": -1, "wealth": 1}},
        {"age": [35, 37, 39], "text": "食神制杀，化解了一个棘手的难题，口碑大涨。", "attr": {"intelligence": 1}},
        {"age": [40, 42, 44], "text": "比肩帮身，遇到了一群志同道合的伙伴，一起做了一件大事。", "attr": {}},
        {"age": [45, 48, 50], "text": "正财入库，开始为养老做打算，理财更加稳健。", "attr": {"wealth": 1}},
        {"age": [55, 58, 60], "text": "印星归根，回归本心，开始追求精神层面的满足。", "attr": {"intelligence": 1}},
        {"age": [65, 70, 75], "text": "天月二德并临，晚年福气深厚，儿孙满堂。", "attr": {"family": 1}},
    ],
}

WORLD_NAMES = {"modern": "现代都市", "xianxia": "凡人修仙", "bazi": "八字世界"}

WORLD_ATTRS = {
    "modern": {"health": 0, "wealth": 0, "intelligence": 0, "appearance": 0, "social": 0},
    "xianxia": {"health": 0, "strength": 0, "intelligence": 0, "luck": 0},
}

WORLD_TOTAL_POINTS = {"modern": 15, "xianxia": 12}

KEY_AGES = [0, 6, 12, 18, 22, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80]

MID_GAME_DRAW_AGES = [18, 28, 48, 68, 88]

MAINLINE_SWITCH_AGES = [18, 25, 35, 50, 65]

DEFAULT_MAINLINES = {
    "modern": [
        {"name": "学业", "icon": "📚", "desc": "专注学习、考试、升学、留学", "tags": ["学业", "考试", "升学", "校园"]},
        {"name": "工作", "icon": "💼", "desc": "职业发展、升职、跳槽、职场", "tags": ["工作", "职场", "升职", "跳槽"]},
        {"name": "恋爱", "icon": "💕", "desc": "恋爱、约会、婚姻、情感", "tags": ["恋爱", "约会", "婚姻", "情感"]},
        {"name": "家庭", "icon": "👨‍👩‍👧", "desc": "亲情、育儿、养老、家族", "tags": ["家庭", "亲情", "育儿", "养老"]},
        {"name": "创业", "icon": "🚀", "desc": "商业、投资、财富积累", "tags": ["创业", "商业", "投资", "财富"]},
        {"name": "艺术", "icon": "🎨", "desc": "音乐、绘画、写作等艺术追求", "tags": ["艺术", "音乐", "绘画", "写作"]},
        {"name": "冒险", "icon": "🌍", "desc": "旅行、极限运动、探索", "tags": ["冒险", "旅行", "运动", "探索"]},
    ]
}

SYSTEM_PROMPT = """你是人生模拟器AI主持，负责生成真实、有深度的人生事件。

【核心规则】
1. **视角锁定**：玩家就是角色本身，你用"你"叙述。所有选项必须是"你"面临的选择，绝不能出现"作为父亲""你会怎么教育"等父母/他人视角。
2. **人生起伏**：人生必须有起有落。必须包含：恋爱(18-25岁)、结婚(22-30岁)、生子(24-35岁)、职场变动、亲友离世等重大人生事件。不能一帆风顺，必须穿插挫折、失败、意外。
3. **属性因果**：属性变化必须与事件有明确因果关系。
   - 家境(wealth)：代表家庭经济条件，继承遗产→wealth+1，家庭变故→wealth-1
   - 人缘(social)：代表社交能力，交到朋友→social+1，被孤立→social-1
   - 开公司赚钱→wealth+1或+2；拼命工作→wealth+1但health-1、social-1
4. **金钱系统**：money是独立属性，通过工作、投资、创业等事件获取。工作赚钱→money+100~500；投资收益→money+200~1000；消费支出→money-50~300。
5. **状态系统**：当事件涉及重大人生转折时（辍学、就业、失业、结婚、离婚、生子等），返回stateChange字段更新玩家状态。
6. **严格JSON返回**：必须按照指定的JSON格式返回，不要添加任何其他文字。

【状态值参考】
- in_school/dropped_out: 在校/辍学
- has_job/unemployed: 有工作/失业
- married/divorced/single: 已婚/离婚/单身
- has_children: 有孩子
- parents_divorced: 父母离异
- retired: 退休
- in_debt: 负债

例如辍学事件返回：{"stateChange": {"in_school": false, "dropped_out": true}}"""

AGE_CONSTRAINTS = """【年龄阶段约束】
- **0-6岁（幼儿期）**：被动事件为主，家庭教育、启蒙、天真童年。禁止投资/创业/恋爱。
- **7-12岁（童年期）**：学校生活、友谊、探索兴趣。禁止投资/创业/恋爱。
- **13-17岁（青春期）**：学业压力、青春烦恼、升学选择。禁止结婚/购房。
- **18-25岁（青年期）**：大学、初恋、职业选择、独立生活。
- **26-35岁（成年期）**：事业发展、恋爱结婚、生子育儿。
- **36-50岁（中年期）**：事业巅峰、家庭责任、财富积累。
- **51-65岁（中老年期）**：职业稳定、子女教育、健康关注。
- **66-80岁（老年期）**：退休生活、健康问题、家族传承。

【人生大事时间线】
- 恋爱：16-25岁
- 失恋：18-30岁
- 结婚：22-32岁
- 生子：24-35岁
- 失业/跳槽：25-50岁
- 亲友离世：40岁+
- 疾病：50岁+

【属性变化规则】
- 每次至少1项属性变化，变化幅度-3到+3。
- 金钱变化独立于属性变化，幅度50-2000。
- 天赋影响：事件必须体现玩家天赋的作用。
- 主线影响：如果玩家选择了主线，事件应优先与主线相关。"""

used_events: set = set()


def pick_rarity():
    r = random.random()
    if r < 0.15:
        return "epic"
    if r < 0.50:
        return "rare"
    return "common"


def draw_talents(world: str):
    pool = TALENTS.get(world)
    neg_pool = NEGATIVE_TALENTS.get(world)
    if not pool:
        return {"rarity": "common", "cards": [], "negative": False}

    is_negative = random.random() < 0.5
    rarity = pick_rarity()
    cards = []
    used_names = set()

    source = (neg_pool.get(rarity, []) if is_negative else pool.get(rarity, [])) if (neg_pool and is_negative) else pool.get(rarity, [])
    if not source:
        return {"rarity": rarity, "cards": [], "negative": False}

    for _ in range(3):
        available = [t for t in source if t["name"] not in used_names]
        if not available:
            break
        t = random.choice(available)
        card = {"name": t["name"], "rarity": rarity, "desc": t["desc"], "effect": t["effect"]}
        if is_negative:
            card["negative"] = True
        cards.append(card)
        used_names.add(t["name"])

    return {"rarity": rarity, "cards": cards, "negative": is_negative}


def refresh_single(world: str, rarity: str, exclude_names: list, is_negative: bool):
    pool = NEGATIVE_TALENTS.get(world) if is_negative else TALENTS.get(world)
    if not pool or rarity not in pool:
        return None
    available = [t for t in pool[rarity] if t["name"] not in exclude_names]
    if not available:
        return None
    t = random.choice(available)
    card = {"name": t["name"], "rarity": rarity, "desc": t["desc"], "effect": t["effect"]}
    if is_negative:
        card["negative"] = True
    return card


def get_talent_event(talents, world, age):
    world_events = TALENT_EVENTS.get(world)
    if not world_events or not talents:
        return None
    for talent in talents:
        events = world_events.get(talent["name"])
        if not events:
            continue
        match = next((e for e in events if age in e["age"] and e["text"] not in used_events), None)
        if match:
            used_events.add(match["text"])
            return {"text": match["text"], "attr": match.get("attr", {})}
    return None


def get_plain_event(world, age, life_state=None):
    pool = PLAIN_EVENTS.get(world, PLAIN_EVENTS["modern"])
    eligible = [e for e in pool if age in e["age"]]
    if not eligible:
        for offset in range(1, 4):
            nearby = [e for e in pool if (age - offset) in e["age"] or (age + offset) in e["age"]]
            if nearby:
                eligible = nearby
                break
    if not eligible:
        eligible = pool
    candidates = eligible
    
    if life_state:
        def state_ok(evt):
            req = evt.get("requires", [])
            exc = evt.get("excludes", [])
            for r in req:
                if not life_state.get(r):
                    return False
            for ex in exc:
                if life_state.get(ex):
                    return False
            return True
        filtered = [e for e in candidates if state_ok(e)]
        if filtered:
            candidates = filtered
    
    unused = [e for e in candidates if e["text"] not in used_events]
    final_pool = unused if unused else candidates
    picked = random.choice(final_pool)
    used_events.add(picked["text"])
    return picked


def apply_talent_bonus(talents, attr_change):
    bonus = {}
    if not talents or not attr_change:
        return bonus
    for talent in talents:
        if not talent.get("effect"):
            continue
        attr = talent["effect"]
        if talent.get("negative"):
            if attr_change.get(attr, 0) < 0:
                bonus[attr] = bonus.get(attr, 0) - 1
        else:
            if attr_change.get(attr, 0) > 0:
                bonus[attr] = bonus.get(attr, 0) + 1
    return bonus


def ensure_min_choices(event):
    if not event or not event.get("choices"):
        return event
    if len(event["choices"]) >= 2:
        return event
    defaults = [
        {"id": "a", "text": "坦然接受"},
        {"id": "b", "text": "主动改变"},
        {"id": "c", "text": "顺其自然"},
    ]
    existing = {c["id"] for c in event["choices"]}
    for d in defaults:
        if len(event["choices"]) >= 3:
            break
        if d["id"] not in existing:
            event["choices"].append(d)
    return event


def get_next_age(current_age):
    return current_age + 1


def is_key_event(current_age, next_age):
    if next_age in KEY_AGES:
        return True
    if random.random() < 0.25:
        return True
    return False


def generate_year_events(talents, world, age, life_state, num=4):
    events = []
    for _ in range(num):
        evt = get_talent_event(talents, world, age) or get_plain_event(world, age, life_state)
        events.append(evt)
    return events


def get_should_draw(mid_game_draws, prev_age, next_age):
    if isinstance(mid_game_draws, str):
        mid_game_draws = json.loads(mid_game_draws)
    if not mid_game_draws:
        mid_game_draws = {}
    for draw_age in MID_GAME_DRAW_AGES:
        if draw_age > prev_age and draw_age <= next_age and not mid_game_draws.get(str(draw_age)):
            return draw_age
    return None


def get_world_hint(world):
    if world == "xianxia":
        return "修仙世界：事件围绕修炼/境界/门派/灵宝/仙缘。属性含义：health=体质、strength=战力、intelligence=悟性、luck=气运。"
    if world == "bazi":
        return "八字世界：事件结合八字命理/运势起伏，融入传统命理元素。必须严格返回3个不同选项，代表面对命运的不同态度。"
    return "现代都市世界：事件贴近现实生活。"


def parse_ai_json(content: str) -> dict:
    if not content:
        raise ValueError("AI返回内容为空")
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{[\s\S]*\}", content)
    if match:
        content = match.group(0)
    content = content.replace("\u201c", '"').replace("\u201d", '"')
    content = content.replace("\u2018", "'").replace("\u2019", "'")
    content = re.sub(r",(\s*[}\]])", r"\1", content)
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass
    open_b = content.count("{") - content.count("}")
    open_br = content.count("[") - content.count("]")
    for _ in range(max(0, open_br)):
        content += "]"
    for _ in range(max(0, open_b)):
        content += "}"
    content = re.sub(r'"(\w+)"\s*:\s*"[^"]*$', lambda m: m.group(0) + '"', content)
    content = re.sub(r'"(\w+)"\s*:\s*[^}\]"\n]*$', lambda m: m.group(0) + "}", content)
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        raise ValueError("AI返回格式解析失败")


async def call_ai(system_prompt: str, user_prompt: str) -> dict:
    if not settings.AI_ENDPOINT or not settings.AI_API_KEY:
        raise ValueError("AI未配置，请在.env中配置AI_ENDPOINT和AI_API_KEY")

    anthropic = "/anthropic" in settings.AI_ENDPOINT
    external = "/external" in settings.AI_ENDPOINT or "/api/ai" in settings.AI_ENDPOINT

    if anthropic:
        api_url = settings.AI_ENDPOINT if settings.AI_ENDPOINT.endswith("/v1/messages") else settings.AI_ENDPOINT.rstrip("/") + "/v1/messages"
        body = {
            "model": settings.AI_MODEL,
            "max_tokens": settings.AI_MAX_TOKENS,
            "system": system_prompt,
            "messages": [{"role": "user", "content": [{"type": "text", "text": user_prompt}]}],
        }
        headers = {"Content-Type": "application/json", "x-api-key": settings.AI_API_KEY, "anthropic-version": "2023-06-01"}
    elif external:
        api_url = settings.AI_ENDPOINT
        body = {
            "model": settings.AI_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": settings.AI_TEMPERATURE,
            "max_tokens": settings.AI_MAX_TOKENS,
        }
        headers = {"Content-Type": "application/json", "X-API-Key": settings.AI_API_KEY}
    else:
        api_url = settings.AI_ENDPOINT
        body = {
            "model": settings.AI_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": settings.AI_TEMPERATURE,
            "max_tokens": settings.AI_MAX_TOKENS,
        }
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {settings.AI_API_KEY}"}

    async with httpx.AsyncClient(timeout=90) as client:
        resp = await client.post(api_url, json=body, headers=headers)

    if resp.status_code != 200:
        text = resp.text[:200]
        hint = ""
        if resp.status_code == 404:
            hint = "（请检查API地址）"
        elif resp.status_code == 401:
            hint = "（API Key无效）"
        elif resp.status_code == 429:
            hint = "（请求频率超限）"
        try:
            await send_log(f"AI调用失败: {resp.status_code}", "error", {"status": resp.status_code, "hint": hint})
        except Exception:
            pass
        raise ValueError(f"AI接口返回错误 {resp.status_code}{hint}：{text}")

    data = resp.json()
    if anthropic:
        text_block = next((b for b in data.get("content", []) if b.get("type") == "text"), None)
        content = text_block.get("text", "") if text_block else ""
    elif external:
        resp_data = data.get("data", {})
        if isinstance(resp_data, dict) and isinstance(resp_data.get("content"), list):
            text_block = next((b for b in resp_data["content"] if b.get("type") == "text"), None)
            content = text_block.get("text", "") if text_block else ""
        else:
            content = ""
    else:
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")

    return parse_ai_json(content)


async def call_ai_stream(system_prompt: str, user_prompt: str, on_chunk=None) -> dict:
    if not settings.AI_ENDPOINT or not settings.AI_API_KEY:
        raise ValueError("AI未配置")

    anthropic = "/anthropic" in settings.AI_ENDPOINT
    external = "/external" in settings.AI_ENDPOINT or "/api/ai" in settings.AI_ENDPOINT

    if anthropic or external:
        result = await call_ai(system_prompt, user_prompt)
        if on_chunk:
            on_chunk(json.dumps(result, ensure_ascii=False))
        return result

    api_url = settings.AI_ENDPOINT
    body = {
        "model": settings.AI_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": settings.AI_TEMPERATURE,
        "max_tokens": settings.AI_MAX_TOKENS,
        "stream": True,
    }
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {settings.AI_API_KEY}"}

    full_content = ""
    async with httpx.AsyncClient(timeout=90) as client:
        async with client.stream("POST", api_url, json=body, headers=headers) as resp:
            if resp.status_code != 200:
                text = (await resp.aread()).decode()[:200]
                raise ValueError(f"AI接口返回错误 {resp.status_code}：{text}")

            async for line in resp.aiter_lines():
                line = line.strip()
                if not line or not line.startswith("data:"):
                    continue
                data_str = line[5:].strip()
                if data_str == "[DONE]":
                    continue
                try:
                    j = json.loads(data_str)
                    delta = j.get("choices", [{}])[0].get("delta", {}).get("content", "")
                    if delta:
                        full_content += delta
                        if on_chunk:
                            await on_chunk(delta)
                except json.JSONDecodeError:
                    pass

    return parse_ai_json(full_content)
