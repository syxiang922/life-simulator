"""
天赋数据模块

定义人生模拟器中所有世界线的天赋数据，包括：
- 天赋等级配置（TALENT_GRADES）：各等级的权重和中文名称
- 年龄分组（AGE_GROUPS）：天赋按年龄阶段划分
- 现代世界天赋（MODERN_TALENTS）：现代生活各类天赋，分正面和负面
- 仙侠世界天赋（XIANXIA_TALENTS）：修仙世界各类天赋，如灵根、体质等
- 八字命理天赋（BAZI_TALENTS）：命理主题天赋，如贵人星、凶煞星等

每个天赋包含ID、名称、等级、描述、效果（属性修正和标签）和稀有度。
"""

# 天赋等级配置
# weight: 抽取权重（概率占比），label: 等级中文名称
TALENT_GRADES = {
    "SS": {"weight": 0.03, "label": "传说"},
    "S": {"weight": 0.07, "label": "史诗"},
    "A": {"weight": 0.15, "label": "稀有"},
    "B": {"weight": 0.25, "label": "优良"},
    "C": {"weight": 0.30, "label": "普通"},
    "D": {"weight": 0.20, "label": "劣质"},
}

# 年龄分组列表，天赋按这些年龄阶段划分
AGE_GROUPS = ["0-6", "6-10", "10-18", "18-30", "30-50", "50+"]

# 现代世界天赋数据
# 按年龄阶段分组，每个阶段包含 positive（正面天赋）和 negative（负面天赋）
MODERN_TALENTS = {
    "0-6": {
        "positive": [
            {"id": "talent_mod_001", "name": "早慧", "grade": "B", "desc": "比同龄人更早学会说话和走路，认知能力超常。", "effect": {"stats_mod": {"intelligence": 1}, "tags_add": ["early_bloomer"]}, "rarity": 0.20},
            {"id": "talent_mod_002", "name": "壮实如牛", "grade": "B", "desc": "从小身体素质就特别好，很少生病。", "effect": {"stats_mod": {"health": 1}, "tags_add": ["athlete_potential"]}, "rarity": 0.20},
            {"id": "talent_mod_003", "name": "人见人爱", "grade": "A", "desc": "天生的可爱面孔，谁见了都想抱一抱。", "effect": {"stats_mod": {"appearance": 1, "social": 1}, "tags_add": ["charming"]}, "rarity": 0.10},
            {"id": "talent_mod_004", "name": "富二代", "grade": "SS", "desc": "含着金钥匙出生，家里什么都不缺。", "effect": {"stats_mod": {"wealth": 3}, "tags_add": ["rich_family"]}, "rarity": 0.03},
            {"id": "talent_mod_005", "name": "音乐神童", "grade": "A", "desc": "对旋律有着超乎常人的敏感，哼歌从不跑调。", "effect": {"stats_mod": {"intelligence": 1}, "tags_add": ["music_talent"]}, "rarity": 0.10},
            {"id": "talent_mod_006", "name": "好动宝宝", "grade": "C", "desc": "精力旺盛，在家待不住，总爱往外跑。", "effect": {"stats_mod": {"health": 1}, "tags_add": []}, "rarity": 0.30},
            {"id": "talent_mod_007", "name": "模仿达人", "grade": "C", "desc": "特别善于模仿大人的动作和语言，学习能力很强。", "effect": {"stats_mod": {"intelligence": 1}, "tags_add": ["fast_learner"]}, "rarity": 0.25},
            {"id": "talent_mod_008", "name": "小画家", "grade": "B", "desc": "从涂鸦开始就展现出对色彩的天赋。", "effect": {"stats_mod": {"intelligence": 1}, "tags_add": ["art_talent"]}, "rarity": 0.18},
            {"id": "talent_mod_009", "name": "天生领袖", "grade": "S", "desc": "从小就是孩子王，其他小朋友都愿意听你的。", "effect": {"stats_mod": {"social": 2}, "tags_add": ["leader"]}, "rarity": 0.06},
            {"id": "talent_mod_010", "name": "过目不忘", "grade": "SS", "desc": "看一遍就能记住的东西，别人要学十遍。", "effect": {"stats_mod": {"intelligence": 3}, "tags_add": ["genius_memory"]}, "rarity": 0.02},
        ],
        "negative": [
            {"id": "talent_mod_n001", "name": "体弱多病", "grade": "D", "desc": "三天两头往医院跑，父母为此操碎了心。", "effect": {"stats_mod": {"health": -2}, "tags_add": ["sickly"]}, "rarity": 0.20},
            {"id": "talent_mod_n002", "name": "发育迟缓", "grade": "D", "desc": "比同龄人晚了好几个月才学会走路说话。", "effect": {"stats_mod": {"intelligence": -1}, "tags_add": ["late_bloomer"]}, "rarity": 0.18},
            {"id": "talent_mod_n003", "name": "爱哭鬼", "grade": "C", "desc": "动不动就哭，怎么哄都哄不好。", "effect": {"stats_mod": {"social": -1}, "tags_add": ["crybaby"]}, "rarity": 0.25},
            {"id": "talent_mod_n004", "name": "过敏体质", "grade": "C", "desc": "对很多东西过敏，饮食和出行都有诸多限制。", "effect": {"stats_mod": {"health": -1}, "tags_add": ["allergic"]}, "rarity": 0.22},
            {"id": "talent_mod_n005", "name": "先天弱视", "grade": "B", "desc": "天生视力不好，需要戴眼镜矫正。", "effect": {"stats_mod": {"appearance": -1}, "tags_add": ["poor_eyesight"]}, "rarity": 0.15},
            {"id": "talent_mod_n006", "name": "夜啼郎", "grade": "D", "desc": "每到半夜就哭闹不止，全家人都睡不好觉。", "effect": {"stats_mod": {"health": -1, "social": -1}, "tags_add": ["insomniac"]}, "rarity": 0.15},
        ],
    },
    "6-10": {
        "positive": [
            {"id": "talent_mod_011", "name": "学霸苗子", "grade": "A", "desc": "成绩总是名列前茅，老师眼中的模范学生。", "effect": {"stats_mod": {"intelligence": 2}, "tags_add": ["study_talent"]}, "rarity": 0.10},
            {"id": "talent_mod_012", "name": "运动小将", "grade": "B", "desc": "校运会上的常客，跑步总是拿第一。", "effect": {"stats_mod": {"health": 2}, "tags_add": ["athlete_potential"]}, "rarity": 0.18},
            {"id": "talent_mod_013", "name": "交际小能手", "grade": "B", "desc": "朋友遍全校，走到哪儿都受欢迎。", "effect": {"stats_mod": {"social": 2}, "tags_add": ["social_butterfly"]}, "rarity": 0.18},
            {"id": "talent_mod_014", "name": "才艺之星", "grade": "A", "desc": "钢琴、画画、舞蹈样样精通，是文艺汇演的台柱子。", "effect": {"stats_mod": {"intelligence": 1, "appearance": 1}, "tags_add": ["art_talent", "music_talent"]}, "rarity": 0.08},
            {"id": "talent_mod_015", "name": "小发明家", "grade": "S", "desc": "动手能力超强，总爱鼓捣些稀奇古怪的小发明。", "effect": {"stats_mod": {"intelligence": 2}, "tags_add": ["inventor"]}, "rarity": 0.05},
            {"id": "talent_mod_016", "name": "少年老成", "grade": "B", "desc": "说话做事都比同龄人成熟，大人都说你像个大人。", "effect": {"stats_mod": {"intelligence": 1, "social": 1}, "tags_add": ["mature"]}, "rarity": 0.15},
            {"id": "talent_mod_017", "name": "零花钱大师", "grade": "C", "desc": "特别会攒零花钱，储蓄罐比谁都满。", "effect": {"stats_mod": {"wealth": 1}, "tags_add": ["frugal"]}, "rarity": 0.25},
            {"id": "talent_mod_018", "name": "天生好嗓子", "grade": "A", "desc": "唱歌特别好听，学校合唱团的领唱。", "effect": {"stats_mod": {"appearance": 1, "social": 1}, "tags_add": ["singer"]}, "rarity": 0.10},
        ],
        "negative": [
            {"id": "talent_mod_n011", "name": "多动症", "grade": "C", "desc": "上课坐不住，注意力很难集中。", "effect": {"stats_mod": {"intelligence": -1}, "tags_add": ["adhd"]}, "rarity": 0.20},
            {"id": "talent_mod_n012", "name": "小胖墩", "grade": "C", "desc": "爱吃零食不爱运动，体重超标。", "effect": {"stats_mod": {"health": -1, "appearance": -1}, "tags_add": ["overweight"]}, "rarity": 0.20},
            {"id": "talent_mod_n013", "name": "校园边缘人", "grade": "D", "desc": "总是融不进同学圈子，课间一个人待着。", "effect": {"stats_mod": {"social": -2}, "tags_add": ["lonely"]}, "rarity": 0.15},
            {"id": "talent_mod_n014", "name": "拖延症早期", "grade": "D", "desc": "作业总是拖到最后一刻才写。", "effect": {"stats_mod": {"intelligence": -1}, "tags_add": ["procrastinator"]}, "rarity": 0.25},
            {"id": "talent_mod_n015", "name": "被欺负的命", "grade": "C", "desc": "不知为何总被同学欺负，却不敢告诉老师。", "effect": {"stats_mod": {"social": -1, "health": -1}, "tags_add": ["bullied"]}, "rarity": 0.15},
            {"id": "talent_mod_n016", "name": "电视儿童", "grade": "D", "desc": "沉迷电视节目，一看就是一整天。", "effect": {"stats_mod": {"intelligence": -1, "health": -1}, "tags_add": ["couch_potato"]}, "rarity": 0.22},
        ],
    },
    "10-18": {
        "positive": [
            {"id": "talent_mod_021", "name": "中考状元", "grade": "S", "desc": "中考成绩名列全市前茅，名校争着要你。", "effect": {"stats_mod": {"intelligence": 2}, "tags_add": ["top_student"]}, "rarity": 0.05},
            {"id": "talent_mod_022", "name": "颜值觉醒", "grade": "A", "desc": "青春期颜值突然飙升，回头率百分之百。", "effect": {"stats_mod": {"appearance": 2}, "tags_add": ["attractive"]}, "rarity": 0.10},
            {"id": "talent_mod_023", "name": "电竞天赋", "grade": "B", "desc": "游戏打得出神入化，有战队来挖你。", "effect": {"stats_mod": {"intelligence": 1}, "tags_add": ["gamer_potential"]}, "rarity": 0.15},
            {"id": "talent_mod_024", "name": "编程天才", "grade": "S", "desc": "初中就开始写代码，高中就拿了竞赛奖。", "effect": {"stats_mod": {"intelligence": 3}, "tags_add": ["coding_talent"]}, "rarity": 0.04},
            {"id": "talent_mod_025", "name": "社交达人", "grade": "A", "desc": "人脉广泛，从学生会到社团都有你的人。", "effect": {"stats_mod": {"social": 2}, "tags_add": ["social_butterfly"]}, "rarity": 0.10},
            {"id": "talent_mod_026", "name": "体育特长", "grade": "A", "desc": "专项体育能力突出，已达到二级运动员水平。", "effect": {"stats_mod": {"health": 2}, "tags_add": ["athlete_potential"]}, "rarity": 0.08},
            {"id": "talent_mod_027", "name": "创业种子", "grade": "B", "desc": "高中就开始做小生意，赚到了第一桶金。", "effect": {"stats_mod": {"wealth": 1}, "tags_add": ["entrepreneur"]}, "rarity": 0.15},
            {"id": "talent_mod_028", "name": "逆天改命", "grade": "SS", "desc": "从逆境中奋起，靠自己的努力翻盘了人生。", "effect": {"stats_mod": {"intelligence": 2, "social": 1}, "tags_add": ["comeback_king"]}, "rarity": 0.02},
            {"id": "talent_mod_029", "name": "文艺才子", "grade": "B", "desc": "写作、书法、演讲样样在行，校园里的文艺标杆。", "effect": {"stats_mod": {"intelligence": 1, "appearance": 1}, "tags_add": ["literary_talent"]}, "rarity": 0.12},
            {"id": "talent_mod_030", "name": "学生会主席", "grade": "A", "desc": "成功竞选学生会主席，领导力得到锻炼。", "effect": {"stats_mod": {"social": 2}, "tags_add": ["leader"]}, "rarity": 0.07},
        ],
        "negative": [
            {"id": "talent_mod_n021", "name": "叛逆少年", "grade": "C", "desc": "跟父母对着干，跟老师对着干，谁的话都不听。", "effect": {"stats_mod": {"social": -1}, "tags_add": ["rebellious"]}, "rarity": 0.22},
            {"id": "talent_mod_n022", "name": "网瘾少年", "grade": "D", "desc": "沉迷网络游戏，成绩一落千丈。", "effect": {"stats_mod": {"intelligence": -2, "health": -1}, "tags_add": ["internet_addict"]}, "rarity": 0.18},
            {"id": "talent_mod_n023", "name": "校园霸凌受害者", "grade": "C", "desc": "被同学排挤和欺负，每天都想逃学。", "effect": {"stats_mod": {"social": -2, "health": -1}, "tags_add": ["bullied"]}, "rarity": 0.12},
            {"id": "talent_mod_n024", "name": "早恋翻车", "grade": "D", "desc": "早恋被发现，成绩下滑，还被叫家长。", "effect": {"stats_mod": {"intelligence": -1, "social": -1}, "tags_add": ["heartbroken"]}, "rarity": 0.20},
            {"id": "talent_mod_n025", "name": "偏科王", "grade": "C", "desc": "数学满分语文不及格，或者反过来。", "effect": {"stats_mod": {"intelligence": -1}, "tags_add": ["unbalanced"]}, "rarity": 0.25},
            {"id": "talent_mod_n026", "name": "自卑体质", "grade": "D", "desc": "总觉得自己不如别人，做事畏畏缩缩。", "effect": {"stats_mod": {"social": -2}, "tags_add": ["low_self_esteem"]}, "rarity": 0.18},
            {"id": "talent_mod_n027", "name": "意外受伤", "grade": "C", "desc": "一次运动中意外受伤，留下了后遗症。", "effect": {"stats_mod": {"health": -2}, "tags_add": ["injured"]}, "rarity": 0.10},
        ],
    },
    "18-30": {
        "positive": [
            {"id": "talent_mod_031", "name": "名校光环", "grade": "S", "desc": "985/211毕业，简历投出去就有人抢。", "effect": {"stats_mod": {"intelligence": 2, "wealth": 1}, "tags_add": ["elite_edu"]}, "rarity": 0.05},
            {"id": "talent_mod_032", "name": "创业成功", "grade": "SS", "desc": "大学期间创业成功，拿到了第一笔融资。", "effect": {"stats_mod": {"wealth": 3}, "tags_add": ["entrepreneur"]}, "rarity": 0.02},
            {"id": "talent_mod_033", "name": "职场新星", "grade": "A", "desc": "入职就展现出过人能力，升职加薪快得飞起。", "effect": {"stats_mod": {"wealth": 2}, "tags_add": ["career_fast_track"]}, "rarity": 0.08},
            {"id": "talent_mod_034", "name": "命中注定", "grade": "A", "desc": "遇到了灵魂伴侣，感情甜蜜稳定。", "effect": {"stats_mod": {"social": 2}, "tags_add": ["true_love"]}, "rarity": 0.08},
            {"id": "talent_mod_035", "name": "投资眼光", "grade": "S", "desc": "对市场有敏锐的直觉，买什么涨什么。", "effect": {"stats_mod": {"wealth": 2}, "tags_add": ["investor"]}, "rarity": 0.04},
            {"id": "talent_mod_036", "name": "人脉王", "grade": "B", "desc": "三教九流都有朋友，需要帮忙时一个电话搞定。", "effect": {"stats_mod": {"social": 2}, "tags_add": ["well_connected"]}, "rarity": 0.12},
            {"id": "talent_mod_037", "name": "技术大牛", "grade": "S", "desc": "技术能力业界闻名，猎头天天打电话挖人。", "effect": {"stats_mod": {"intelligence": 2, "wealth": 1}, "tags_add": ["tech_elite"]}, "rarity": 0.05},
            {"id": "talent_mod_038", "name": "健身达人", "grade": "B", "desc": "身材管理得当，八块腹肌人鱼线。", "effect": {"stats_mod": {"health": 1, "appearance": 1}, "tags_add": ["fitness"]}, "rarity": 0.15},
            {"id": "talent_mod_039", "name": "自媒体博主", "grade": "A", "desc": "短视频或公众号意外走红，粉丝暴涨。", "effect": {"stats_mod": {"wealth": 1, "social": 1}, "tags_add": ["influencer"]}, "rarity": 0.08},
        ],
        "negative": [
            {"id": "talent_mod_n031", "name": "失业危机", "grade": "D", "desc": "被裁员，简历投了几百份石沉大海。", "effect": {"stats_mod": {"wealth": -2, "social": -1}, "tags_add": ["unemployed"]}, "rarity": 0.15},
            {"id": "talent_mod_n032", "name": "赌徒心理", "grade": "D", "desc": "迷上了赌博，赢了还想赢，输了想翻本。", "effect": {"stats_mod": {"wealth": -3}, "tags_add": ["gambler"]}, "rarity": 0.10},
            {"id": "talent_mod_n033", "name": "社畜命", "grade": "C", "desc": "996是常态，到哪都是最累的那个。", "effect": {"stats_mod": {"health": -2}, "tags_add": ["workaholic"]}, "rarity": 0.22},
            {"id": "talent_mod_n034", "name": "情感骗子", "grade": "D", "desc": "遇到了渣男/渣女，被骗了感情和钱。", "effect": {"stats_mod": {"social": -2, "wealth": -1}, "tags_add": ["heartbroken"]}, "rarity": 0.12},
            {"id": "talent_mod_n035", "name": "月光族", "grade": "C", "desc": "赚多少花多少，信用卡永远在最低还款。", "effect": {"stats_mod": {"wealth": -1}, "tags_add": ["spendthrift"]}, "rarity": 0.25},
            {"id": "talent_mod_n036", "name": "被骗了", "grade": "C", "desc": "被各种套路骗了一笔钱，血本无归。", "effect": {"stats_mod": {"wealth": -2}, "tags_add": ["scammed"]}, "rarity": 0.10},
            {"id": "talent_mod_n037", "name": "过劳肥", "grade": "D", "desc": "工作压力大导致暴饮暴食，胖了三十斤。", "effect": {"stats_mod": {"health": -1, "appearance": -1}, "tags_add": ["overweight"]}, "rarity": 0.18},
        ],
    },
    "30-50": {
        "positive": [
            {"id": "talent_mod_041", "name": "事业巅峰", "grade": "S", "desc": "事业达到巅峰，成为行业内有头有脸的人物。", "effect": {"stats_mod": {"wealth": 2, "social": 1}, "tags_add": ["career_peak"]}, "rarity": 0.05},
            {"id": "talent_mod_042", "name": "投资翻倍", "grade": "A", "desc": "早年投资的项目终于上市，身价翻了好几倍。", "effect": {"stats_mod": {"wealth": 3}, "tags_add": ["investor"]}, "rarity": 0.08},
            {"id": "talent_mod_043", "name": "家庭美满", "grade": "A", "desc": "家庭和睦，孩子听话，是周围人羡慕的对象。", "effect": {"stats_mod": {"social": 2}, "tags_add": ["family_happy"]}, "rarity": 0.10},
            {"id": "talent_mod_044", "name": "养生有道", "grade": "B", "desc": "注重健康管理，身体状态比年轻时还好。", "effect": {"stats_mod": {"health": 2}, "tags_add": ["health_conscious"]}, "rarity": 0.15},
            {"id": "talent_mod_045", "name": "中年逆袭", "grade": "SS", "desc": "不惑之年毅然转型，意外获得了巨大成功。", "effect": {"stats_mod": {"wealth": 2, "intelligence": 1}, "tags_add": ["late_bloomer"]}, "rarity": 0.02},
            {"id": "talent_mod_046", "name": "贵人相助", "grade": "A", "desc": "遇到了人生中最重要的贵人，事业一路绿灯。", "effect": {"stats_mod": {"social": 2, "wealth": 1}, "tags_add": ["patron"]}, "rarity": 0.06},
        ],
        "negative": [
            {"id": "talent_mod_n041", "name": "中年危机", "grade": "C", "desc": "事业遇到瓶颈，每天焦虑到睡不着。", "effect": {"stats_mod": {"health": -1, "social": -1}, "tags_add": ["midlife_crisis"]}, "rarity": 0.22},
            {"id": "talent_mod_n042", "name": "投资失败", "grade": "D", "desc": "重仓的项目暴雷了，积蓄打水漂。", "effect": {"stats_mod": {"wealth": -3}, "tags_add": ["bankrupt"]}, "rarity": 0.10},
            {"id": "talent_mod_n043", "name": "三高缠身", "grade": "C", "desc": "高血压高血脂高血糖，身体亮起了红灯。", "effect": {"stats_mod": {"health": -2}, "tags_add": ["chronic_illness"]}, "rarity": 0.18},
            {"id": "talent_mod_n044", "name": "婚变", "grade": "D", "desc": "婚姻出现裂痕，家庭面临分崩离析。", "effect": {"stats_mod": {"social": -3}, "tags_add": ["divorced"]}, "rarity": 0.08},
            {"id": "talent_mod_n045", "name": "职场天花板", "grade": "C", "desc": "升职无望，干着同样的活拿着一样的工资。", "effect": {"stats_mod": {"wealth": -1}, "tags_add": ["stagnant"]}, "rarity": 0.20},
            {"id": "talent_mod_n046", "name": "脱发危机", "grade": "D", "desc": "发际线疯狂后退，颜值断崖式下跌。", "effect": {"stats_mod": {"appearance": -2}, "tags_add": ["balding"]}, "rarity": 0.15},
        ],
    },
    "50+": {
        "positive": [
            {"id": "talent_mod_051", "name": "退休生活家", "grade": "B", "desc": "退休后活出了新花样，比上班时还精彩。", "effect": {"stats_mod": {"social": 1, "health": 1}, "tags_add": ["retired_happy"]}, "rarity": 0.15},
            {"id": "talent_mod_052", "name": "儿孙满堂", "grade": "A", "desc": "子女孝顺，孙辈可爱，天伦之乐不过如此。", "effect": {"stats_mod": {"social": 2}, "tags_add": ["family_happy"]}, "rarity": 0.10},
            {"id": "talent_mod_053", "name": "老当益壮", "grade": "S", "desc": "年过半百身体硬朗，跑马拉松不在话下。", "effect": {"stats_mod": {"health": 3}, "tags_add": ["fit_elder"]}, "rarity": 0.04},
            {"id": "talent_mod_054", "name": "老有所为", "grade": "A", "desc": "退休后开始了一项新事业，反而更成功了。", "effect": {"stats_mod": {"wealth": 1, "intelligence": 1}, "tags_add": ["second_career"]}, "rarity": 0.07},
            {"id": "talent_mod_055", "name": "桃李天下", "grade": "A", "desc": "一生教书育人，学生们都对你感恩戴德。", "effect": {"stats_mod": {"social": 2}, "tags_add": ["respected"]}, "rarity": 0.08},
        ],
        "negative": [
            {"id": "talent_mod_n051", "name": "慢性病缠身", "grade": "C", "desc": "各种慢性病找上门来，药罐子离不开了。", "effect": {"stats_mod": {"health": -2}, "tags_add": ["chronic_illness"]}, "rarity": 0.22},
            {"id": "talent_mod_n052", "name": "空巢老人", "grade": "D", "desc": "子女常年在外，一个人孤零零地过日子。", "effect": {"stats_mod": {"social": -2}, "tags_add": ["lonely"]}, "rarity": 0.15},
            {"id": "talent_mod_n053", "name": "被骗养老钱", "grade": "D", "desc": "被保健品骗子忽悠了，积蓄花了一大半。", "effect": {"stats_mod": {"wealth": -2}, "tags_add": ["scammed"]}, "rarity": 0.12},
            {"id": "talent_mod_n054", "name": "丧偶之痛", "grade": "D", "desc": "老伴走了，生活仿佛失去了全部意义。", "effect": {"stats_mod": {"social": -3, "health": -1}, "tags_add": ["widowed"]}, "rarity": 0.08},
            {"id": "talent_mod_n055", "name": "行动不便", "grade": "C", "desc": "腿脚不好使了，出门都需要人搀扶。", "effect": {"stats_mod": {"health": -2}, "tags_add": ["mobility_issue"]}, "rarity": 0.18},
        ],
    },
}

# 仙侠世界天赋数据
# 包含灵根、体质、剑道等修仙特色天赋，按年龄阶段分组
XIANXIA_TALENTS = {
    "0-6": {
        "positive": [
            {"id": "talent_xxx_001", "name": "灵根初显", "grade": "B", "desc": "幼年便感知灵气，同龄人还在玩泥巴你已能吐纳。", "effect": {"stats_mod": {"intelligence": 1}, "tags_add": ["spiritual_root"]}, "rarity": 0.18},
            {"id": "talent_xxx_002", "name": "天生神力", "grade": "B", "desc": "出生时力量惊人，五岁就能举起百斤巨石。", "effect": {"stats_mod": {"strength": 1}, "tags_add": ["athlete_potential"]}, "rarity": 0.18},
            {"id": "talent_xxx_003", "name": "灵兽亲和", "grade": "A", "desc": "灵兽对你格外亲近，连凶兽都不愿伤你。", "effect": {"stats_mod": {"luck": 1, "intelligence": 1}, "tags_add": ["beast_tamer"]}, "rarity": 0.08},
            {"id": "talent_xxx_004", "name": "先天道体", "grade": "SS", "desc": "天生与天道法则契合，修炼几乎无瓶颈。", "effect": {"stats_mod": {"intelligence": 3}, "tags_add": ["dao_body"]}, "rarity": 0.02},
            {"id": "talent_xxx_005", "name": "灵药直觉", "grade": "B", "desc": "天生的辨识灵药能力，采药从未失手。", "effect": {"stats_mod": {"luck": 1}, "tags_add": ["herbalist"]}, "rarity": 0.15},
        ],
        "negative": [
            {"id": "talent_xxx_n001", "name": "经脉堵塞", "grade": "D", "desc": "灵力运行受阻，修炼比别人慢三倍。", "effect": {"stats_mod": {"intelligence": -2}, "tags_add": ["blocked_meridians"]}, "rarity": 0.20},
            {"id": "talent_xxx_n002", "name": "体质虚弱", "grade": "C", "desc": "肉身孱弱，扛不住高强度修炼。", "effect": {"stats_mod": {"health": -1}, "tags_add": ["frail"]}, "rarity": 0.22},
        ],
    },
    "6-10": {
        "positive": [
            {"id": "talent_xxx_011", "name": "剑心通明", "grade": "A", "desc": "对剑道有天然的领悟力，练剑事半功倍。", "effect": {"stats_mod": {"strength": 2}, "tags_add": ["sword_heart"]}, "rarity": 0.08},
            {"id": "talent_xxx_012", "name": "悟性不凡", "grade": "B", "desc": "参悟功法的速度比同辈快上三分。", "effect": {"stats_mod": {"intelligence": 2}, "tags_add": ["fast_learner"]}, "rarity": 0.15},
            {"id": "talent_xxx_013", "name": "炼丹手感", "grade": "A", "desc": "火候掌控精准，炼丹成色总比别人好。", "effect": {"stats_mod": {"intelligence": 1, "luck": 1}, "tags_add": ["alchemist"]}, "rarity": 0.10},
        ],
        "negative": [
            {"id": "talent_xxx_n011", "name": "资质平庸", "grade": "C", "desc": "悟性平平，别人一遍会的你要练十遍。", "effect": {"stats_mod": {"intelligence": -1}, "tags_add": ["slow_learner"]}, "rarity": 0.25},
            {"id": "talent_xxx_n012", "name": "灵气过敏", "grade": "D", "desc": "灵气浓度一高就头晕，限制修炼效率。", "effect": {"stats_mod": {"strength": -1, "health": -1}, "tags_add": ["qi_allergic"]}, "rarity": 0.15},
        ],
    },
    "10-18": {
        "positive": [
            {"id": "talent_xxx_021", "name": "天灵根", "grade": "SS", "desc": "万年难遇的天灵根，修炼速度是常人数倍。", "effect": {"stats_mod": {"intelligence": 3}, "tags_add": ["heavenly_root"]}, "rarity": 0.02},
            {"id": "talent_xxx_022", "name": "剑骨", "grade": "S", "desc": "天生剑骨，剑道一途无往不利。", "effect": {"stats_mod": {"strength": 3}, "tags_add": ["sword_bone"]}, "rarity": 0.04},
            {"id": "talent_xxx_023", "name": "混沌体质", "grade": "S", "desc": "体内蕴含混沌之力，肉身强横无比。", "effect": {"stats_mod": {"health": 3}, "tags_add": ["chaos_body"]}, "rarity": 0.04},
            {"id": "talent_xxx_024", "name": "龙骨凤血", "grade": "A", "desc": "体内流淌龙凤血脉，战力远超同阶。", "effect": {"stats_mod": {"strength": 2, "health": 1}, "tags_add": ["dragon_blood"]}, "rarity": 0.07},
        ],
        "negative": [
            {"id": "talent_xxx_n021", "name": "走火入魔", "grade": "D", "desc": "修炼时容易失控，暗伤经脉。", "effect": {"stats_mod": {"health": -2}, "tags_add": ["qigong_deviation"]}, "rarity": 0.15},
            {"id": "talent_xxx_n022", "name": "心魔种子", "grade": "C", "desc": "修炼越深心魔越强，时时受其侵扰。", "effect": {"stats_mod": {"intelligence": -1, "health": -1}, "tags_add": ["inner_demon"]}, "rarity": 0.18},
        ],
    },
    "18-30": {
        "positive": [
            {"id": "talent_xxx_031", "name": "前世记忆", "grade": "S", "desc": "前世修为碎片觉醒，起点比旁人高出数个境界。", "effect": {"stats_mod": {"intelligence": 2, "luck": 1}, "tags_add": ["past_life"]}, "rarity": 0.05},
            {"id": "talent_xxx_032", "name": "丹道奇才", "grade": "A", "desc": "天生的炼丹天赋，丹成率极高。", "effect": {"stats_mod": {"intelligence": 2, "luck": 1}, "tags_add": ["alchemy_genius"]}, "rarity": 0.08},
            {"id": "talent_xxx_033", "name": "神识超群", "grade": "A", "desc": "神识范围远超同辈，战斗中先机尽占。", "effect": {"stats_mod": {"intelligence": 2}, "tags_add": ["divine_sense"]}, "rarity": 0.08},
        ],
        "negative": [
            {"id": "talent_xxx_n031", "name": "五行相克", "grade": "D", "desc": "五行属性互相排斥，功法难以精进。", "effect": {"stats_mod": {"strength": -2}, "tags_add": ["element_clash"]}, "rarity": 0.15},
            {"id": "talent_xxx_n032", "name": "因果缠身", "grade": "C", "desc": "前世因果未了，厄运如影随形。", "effect": {"stats_mod": {"luck": -2}, "tags_add": ["karmic_debt"]}, "rarity": 0.18},
        ],
    },
    "30-50": {
        "positive": [
            {"id": "talent_xxx_041", "name": "万法归一", "grade": "SS", "desc": "天下万法皆可一念通悟，修为增长骇人。", "effect": {"stats_mod": {"intelligence": 3}, "tags_add": ["all_laws"]}, "rarity": 0.02},
            {"id": "talent_xxx_042", "name": "鸿蒙圣体", "grade": "S", "desc": "开天辟地级别的体质，修炼任何功法皆为大乘。", "effect": {"stats_mod": {"health": 3}, "tags_add": ["holy_body"]}, "rarity": 0.04},
            {"id": "talent_xxx_043", "name": "大道之子", "grade": "S", "desc": "大道法则主动亲近，悟道速度是常人百倍。", "effect": {"stats_mod": {"intelligence": 2, "luck": 2}, "tags_add": ["dao_child"]}, "rarity": 0.04},
        ],
        "negative": [
            {"id": "talent_xxx_n041", "name": "道基崩碎", "grade": "D", "desc": "道基出现裂痕，修为随时可能崩塌。", "effect": {"stats_mod": {"health": -2, "intelligence": -1}, "tags_add": ["foundation_crack"]}, "rarity": 0.10},
            {"id": "talent_xxx_n042", "name": "魔血觉醒", "grade": "C", "desc": "体内流淌魔血，正道功法难以修炼。", "effect": {"stats_mod": {"intelligence": -2}, "tags_add": ["demon_blood"]}, "rarity": 0.12},
        ],
    },
    "50+": {
        "positive": [
            {"id": "talent_xxx_051", "name": "不死不灭", "grade": "SS", "desc": "肉身不灭神魂不散，纵使粉身碎骨亦可重生。", "effect": {"stats_mod": {"health": 3, "luck": 2}, "tags_add": ["immortal"]}, "rarity": 0.02},
            {"id": "talent_xxx_052", "name": "造化之主", "grade": "S", "desc": "夺天地造化，点石成金，化腐朽为神奇。", "effect": {"stats_mod": {"luck": 3}, "tags_add": ["creation_lord"]}, "rarity": 0.04},
            {"id": "talent_xxx_053", "name": "星辰之主", "grade": "S", "desc": "可引星辰之力为己用，举手投足间星辰坠落。", "effect": {"stats_mod": {"strength": 3}, "tags_add": ["star_lord"]}, "rarity": 0.04},
        ],
        "negative": [
            {"id": "talent_xxx_n051", "name": "万劫不复", "grade": "D", "desc": "每渡一次劫，根基就损一分。", "effect": {"stats_mod": {"health": -3}, "tags_add": ["doomed"]}, "rarity": 0.10},
            {"id": "talent_xxx_n052", "name": "宿命之敌", "grade": "C", "desc": "命中注定有一个无法战胜的对手。", "effect": {"stats_mod": {"luck": -2}, "tags_add": ["destined_rival"]}, "rarity": 0.12},
        ],
    },
}

# 八字命理天赋数据
# 包含各种吉星凶煞命格天赋，按年龄阶段分组
BAZI_TALENTS = {
    "0-6": {
        "positive": [
            {"id": "talent_bzi_001", "name": "天乙贵人", "grade": "A", "desc": "命带天乙贵人，大灾大难自有贵人化解。", "effect": {"stats_mod": {"social": 1}, "tags_add": ["noble_person"]}, "rarity": 0.10},
            {"id": "talent_bzi_002", "name": "禄神随身", "grade": "B", "desc": "禄神入命，衣食无忧，生活安稳。", "effect": {"stats_mod": {"wealth": 1, "health": 1}, "tags_add": ["fortune_god"]}, "rarity": 0.18},
            {"id": "talent_bzi_003", "name": "天德合", "grade": "B", "desc": "天德合入命，逢凶化吉，小人远离。", "effect": {"stats_mod": {"health": 1}, "tags_add": ["virtue_star"]}, "rarity": 0.15},
        ],
        "negative": [
            {"id": "talent_bzi_n001", "name": "丧门星临", "grade": "D", "desc": "近期运势低迷，诸事不顺。", "effect": {"stats_mod": {"health": -1, "social": -1}, "tags_add": ["bad_luck"]}, "rarity": 0.18},
            {"id": "talent_bzi_n002", "name": "亡神纠缠", "grade": "C", "desc": "小灾不断，意外频发。", "effect": {"stats_mod": {"health": -1}, "tags_add": ["accident_prone"]}, "rarity": 0.20},
        ],
    },
    "6-10": {
        "positive": [
            {"id": "talent_bzi_011", "name": "文昌暗照", "grade": "B", "desc": "文昌星暗照，学业运势不错，考试总比预想的好。", "effect": {"stats_mod": {"intelligence": 1}, "tags_add": ["study_talent"]}, "rarity": 0.20},
            {"id": "talent_bzi_012", "name": "月德贵人", "grade": "B", "desc": "月德贵人照命，遇事多逢贵人相助。", "effect": {"stats_mod": {"social": 1}, "tags_add": ["noble_person"]}, "rarity": 0.15},
        ],
        "negative": [
            {"id": "talent_bzi_n011", "name": "劫财星动", "grade": "C", "desc": "财运总被截走，辛苦赚来一场空。", "effect": {"stats_mod": {"wealth": -1}, "tags_add": ["wealth_robbed"]}, "rarity": 0.22},
        ],
    },
    "10-18": {
        "positive": [
            {"id": "talent_bzi_021", "name": "文昌星照", "grade": "A", "desc": "文昌星正照命宫，文思泉涌，学业冠绝一方。", "effect": {"stats_mod": {"intelligence": 2}, "tags_add": ["top_student"]}, "rarity": 0.08},
            {"id": "talent_bzi_022", "name": "紫微照命", "grade": "S", "desc": "紫微帝星照命，天生领袖气质，众人追随。", "effect": {"stats_mod": {"social": 2, "wealth": 1}, "tags_add": ["leader"]}, "rarity": 0.04},
            {"id": "talent_bzi_023", "name": "红鸾微动", "grade": "B", "desc": "红鸾星微动，桃花运尚可，异性缘不错。", "effect": {"stats_mod": {"appearance": 1, "social": 1}, "tags_add": ["romantic_luck"]}, "rarity": 0.15},
        ],
        "negative": [
            {"id": "talent_bzi_n021", "name": "桃花带煞", "grade": "C", "desc": "感情波折不断，烂桃花纠缠不清。", "effect": {"stats_mod": {"social": -1}, "tags_add": ["bad_romance"]}, "rarity": 0.20},
            {"id": "talent_bzi_n022", "name": "伤官见官", "grade": "D", "desc": "性格叛逆，容易与权威发生冲突。", "effect": {"stats_mod": {"social": -2}, "tags_add": ["rebellious"]}, "rarity": 0.15},
        ],
    },
    "18-30": {
        "positive": [
            {"id": "talent_bzi_031", "name": "禄马交驰", "grade": "S", "desc": "禄马交驰大贵格，财官双美，名利双收。", "effect": {"stats_mod": {"wealth": 2, "social": 1}, "tags_add": ["wealth_fame"]}, "rarity": 0.04},
            {"id": "talent_bzi_032", "name": "驿马带财", "grade": "A", "desc": "驿马星动且带财，走动中得财，出门遇喜。", "effect": {"stats_mod": {"wealth": 2}, "tags_add": ["travel_wealth"]}, "rarity": 0.08},
            {"id": "talent_bzi_033", "name": "将星入命", "grade": "A", "desc": "将星入命宫，统帅之才，号令四方。", "effect": {"stats_mod": {"social": 2}, "tags_add": ["commander"]}, "rarity": 0.07},
        ],
        "negative": [
            {"id": "talent_bzi_n031", "name": "七杀攻身", "grade": "D", "desc": "小人暗害，压力巨大，举步维艰。", "effect": {"stats_mod": {"social": -2, "health": -1}, "tags_add": ["attacked"]}, "rarity": 0.12},
            {"id": "talent_bzi_n032", "name": "枭神夺食", "grade": "D", "desc": "才华被彻底封印，怀才不遇。", "effect": {"stats_mod": {"intelligence": -2}, "tags_add": ["talent_sealed"]}, "rarity": 0.10},
        ],
    },
    "30-50": {
        "positive": [
            {"id": "talent_bzi_041", "name": "五星朝斗", "grade": "SS", "desc": "五星朝斗大贵格，命格之高百年难遇。", "effect": {"stats_mod": {"social": 3}, "tags_add": ["supreme_fate"]}, "rarity": 0.02},
            {"id": "talent_bzi_042", "name": "天福临命", "grade": "A", "desc": "天福星临命，福报深厚，一生无灾无难。", "effect": {"stats_mod": {"health": 2, "social": 1}, "tags_add": ["blessed"]}, "rarity": 0.07},
            {"id": "talent_bzi_043", "name": "华盖护身", "grade": "B", "desc": "华盖星护命，才艺超群，独树一帜。", "effect": {"stats_mod": {"intelligence": 1, "social": 1}, "tags_add": ["artistic"]}, "rarity": 0.12},
        ],
        "negative": [
            {"id": "talent_bzi_n041", "name": "天罗地网", "grade": "D", "desc": "命运如牢笼，挣扎只会越陷越深。", "effect": {"stats_mod": {"luck": -2, "social": -1}, "tags_add": ["trapped"]}, "rarity": 0.10},
            {"id": "talent_bzi_n042", "name": "五鬼闹判", "grade": "D", "desc": "五鬼缠身，家宅不宁，事业崩塌。", "effect": {"stats_mod": {"social": -2, "health": -1}, "tags_add": ["haunted"]}, "rarity": 0.08},
        ],
    },
    "50+": {
        "positive": [
            {"id": "talent_bzi_051", "name": "九五至尊", "grade": "SS", "desc": "命格至尊，天命所归，位极人臣不在话下。", "effect": {"stats_mod": {"social": 3, "wealth": 2}, "tags_add": ["supreme"]}, "rarity": 0.02},
            {"id": "talent_bzi_052", "name": "三奇贵人", "grade": "S", "desc": "三奇贵人齐聚命宫，万人仰望，福泽深厚。", "effect": {"stats_mod": {"intelligence": 2, "social": 2}, "tags_add": ["three_marvels"]}, "rarity": 0.04},
            {"id": "talent_bzi_053", "name": "龙德星照", "grade": "A", "desc": "龙德星正照，一生命运亨通，万事大吉。", "effect": {"stats_mod": {"health": 2, "social": 1}, "tags_add": ["dragon_virtue"]}, "rarity": 0.07},
        ],
        "negative": [
            {"id": "talent_bzi_n051", "name": "十恶大败", "grade": "D", "desc": "命中最凶之格，事事难成，处处碰壁。", "effect": {"stats_mod": {"wealth": -2, "social": -1}, "tags_add": ["great_defeat"]}, "rarity": 0.08},
            {"id": "talent_bzi_n052", "name": "六亲刑克", "grade": "D", "desc": "克父克母克妻克子，六亲缘尽。", "effect": {"stats_mod": {"social": -3}, "tags_add": ["kinless"]}, "rarity": 0.06},
            {"id": "talent_bzi_n053", "name": "命犯太岁", "grade": "C", "desc": "太岁当头坐，无喜恐有祸。", "effect": {"stats_mod": {"health": -2}, "tags_add": ["tai_sui"]}, "rarity": 0.15},
        ],
    },
}

# 所有世界线天赋的总字典，按世界类型索引
ALL_TALENTS = {
    "modern": MODERN_TALENTS,
    "xianxia": XIANXIA_TALENTS,
    "bazi": BAZI_TALENTS,
}


def _enrich_talents():
    """为所有天赋补充计算字段：槽位权重、是否高级、是否负面、以及衰减配置"""
    # 各等级对应的槽位权重
    grade_slot_weights = {"SS": 3.0, "S": 2.5, "A": 2.0, "B": 1.5, "C": 1.0, "D": 0.5}
    # 身体类天赋关键词
    body_keywords = {"health", "strength", "athlete", "体", "健", "力"}
    # 心智类天赋关键词
    mind_keywords = {"intelligence", "genius", "smart", "悟", "智", "脑"}

    for world, age_groups in ALL_TALENTS.items():
        for age_group, polarity_groups in age_groups.items():
            for polarity, talents in polarity_groups.items():
                for t in talents:
                    grade = t.get("grade", "C")
                    # 根据等级设置槽位权重
                    t["slot_weight"] = grade_slot_weights.get(grade, 1.0)
                    # SS和S级标记为高级天赋
                    t["is_premium"] = grade in ("SS", "S")
                    # 标记是否为负面天赋
                    t.setdefault("negative", polarity == "negative")

                    name_desc = f"{t.get('name', '')} {t.get('desc', '')}".lower()
                    stats = t.get("effect", {}).get("stats_mod", {})

                    # 根据天赋类型设置衰减配置
                    # 身体类天赋：40岁半衰，60岁归零
                    if any(k in name_desc for k in body_keywords) or any(s in stats for s in ("health", "strength")):
                        t["decay_config"] = {"half_age": 40, "null_age": 60}
                    # 心智类天赋：70岁半衰，80岁归零
                    elif any(k in name_desc for k in mind_keywords) or "intelligence" in stats:
                        t["decay_config"] = {"half_age": 70, "null_age": 80}
                    # 其他类型天赋（如财富、社交）：不衰减
                    else:
                        t["decay_config"] = {"half_age": 999, "null_age": 999}

    return ALL_TALENTS


_enrich_talents()
