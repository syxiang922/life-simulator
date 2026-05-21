"""
事件数据模块

定义人生模拟器中所有世界线的事件数据，包括：
- 现代世界（MODERN_EVENTS）：现代都市生活事件
- 仙侠世界（XIANXIA_EVENTS）：修仙世界事件
- 八字命理世界（BAZI_EVENTS）：命理主题事件

每个事件包含标题、内容、标签、选项、属性变化、金钱变化、状态变化等字段，
根据玩家的年龄、状态等条件触发。
"""

# 现代世界事件列表
# 包含现代生活中从幼儿园到退休的各类人生事件，以及现代世界的死亡结局
MODERN_EVENTS = [
    {
        "id": "evt_mod_001", "title": "幼儿园的第一天", "content": "你被妈妈送到幼儿园，看着她离开的背影，眼泪在眼眶里打转。周围的小朋友有的在哭，有的在笑，老师温柔地蹲下来跟你说话。",
        "tags": ["age:3-5", "loc:kindergarten"], "type": "choice",
        "choices": [
            {"id": "a", "text": "勇敢融入", "next_stage": "brave"},
            {"id": "b", "text": "哭着找妈", "next_stage": "cry"},
            {"id": "c", "text": "躲在角落", "next_stage": "hide"}
        ],
        "attr_changes": [{"intelligence": 1, "social": 1}, {"social": -1}, {"social": -1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{}, {}, {}],
        "requires": ["age:3-5"], "excludes": [], "rarity": "common",
    },
    {
        "id": "evt_mod_002", "title": "第一次考试", "content": "小学的第一次考试来了，你拿到试卷的那一刻，心里既紧张又兴奋。题目看起来有些难，但你也做了不少准备。",
        "tags": ["age:7-9", "loc:school", "stat:intelligence>=2"], "type": "choice",
        "choices": [
            {"id": "a", "text": "认真作答", "next_stage": "exam_good"},
            {"id": "b", "text": "偷看同桌", "next_stage": "exam_cheat"},
            {"id": "c", "text": "随便写写", "next_stage": "exam_bad"}
        ],
        "attr_changes": [{"intelligence": 1}, {"intelligence": -1, "social": -1}, {"intelligence": -1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{}, {}, {}],
        "requires": ["in_school", "age:7-9"], "excludes": ["dropped_out"], "rarity": "common",
    },
    {
        "id": "evt_mod_003", "title": "校园霸凌", "content": "放学后，几个高年级的同学把你堵在了校门口。他们嬉皮笑脸地要你交出零花钱，你感到既害怕又愤怒。",
        "tags": ["age:8-14", "loc:school", "category:conflict"], "type": "choice",
        "choices": [
            {"id": "a", "text": "奋起反击", "next_stage": "fight_back"},
            {"id": "b", "text": "默默忍受", "next_stage": "endure"},
            {"id": "c", "text": "报告老师", "next_stage": "tell_teacher"}
        ],
        "attr_changes": [{"health": -1, "social": 1}, {"social": -2, "health": -1}, {"social": 1}],
        "money_changes": [0, -50, 0],
        "state_changes": [{"add": ["brave"], "remove": []}, {"add": ["bullied"], "remove": []}, {"add": [], "remove": []}],
        "requires": ["in_school", "age:8-14"], "excludes": ["dropped_out"], "rarity": "common",
    },
    {
        "id": "evt_mod_004", "title": "中考抉择", "content": "中考成绩出来了，你的分数刚好在一所重点高中和一所普通高中的分数线之间。父母意见不一，你自己也犹豫不决。",
        "tags": ["age:15-16", "loc:home", "category:education"], "type": "choice",
        "choices": [
            {"id": "a", "text": "冲刺重点", "next_stage": "key_high"},
            {"id": "b", "text": "选择普通", "next_stage": "normal_high"},
            {"id": "c", "text": "读职高", "next_stage": "vocational"}
        ],
        "attr_changes": [{"intelligence": 1, "health": -1}, {"intelligence": 0}, {"wealth": 1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{}, {}, {"add": ["vocational"], "remove": ["in_academic"]}],
        "requires": ["in_school", "age:15-16"], "excludes": ["dropped_out"], "rarity": "common",
    },
    {
        "id": "evt_mod_005", "title": "高考前的夜晚", "content": "明天就是高考了，你躺在床上辗转反侧。桌上堆满了复习资料，手机屏幕上满是同学们的加油信息。你的心跳加速，手心微微出汗。",
        "tags": ["age:17-18", "loc:home", "category:education"], "type": "choice",
        "choices": [
            {"id": "a", "text": "再刷题一会", "next_stage": "cram"},
            {"id": "b", "text": "强制入睡", "next_stage": "sleep"},
            {"id": "c", "text": "玩手机放松", "next_stage": "phone"}
        ],
        "attr_changes": [{"intelligence": 1, "health": -1}, {"health": 1}, {"intelligence": -1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{}, {}, {}],
        "requires": ["in_school", "age:17-18"], "excludes": ["dropped_out"], "rarity": "common",
    },
    {
        "id": "evt_mod_006", "title": "大学社团招新", "content": "大学校园里到处都是社团招新的摊位，吉他社、街舞社、创业社、志愿者协会……每个摊位前都有热情的学长学姐在招呼。",
        "tags": ["age:18-20", "loc:university", "category:social"], "type": "choice",
        "choices": [
            {"id": "a", "text": "加入学术社", "next_stage": "academic_club"},
            {"id": "b", "text": "加入创业社", "next_stage": "startup_club"},
            {"id": "c", "text": "加入运动社", "next_stage": "sports_club"}
        ],
        "attr_changes": [{"intelligence": 1}, {"wealth": 1}, {"health": 1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{"add": ["in_club_academic"], "remove": []}, {"add": ["in_club_startup"], "remove": []}, {"add": ["in_club_sports"], "remove": []}],
        "requires": ["in_school", "age:18-20"], "excludes": ["dropped_out"], "rarity": "common",
    },
    {
        "id": "evt_mod_007", "title": "第一次面试", "content": "你穿上了最正式的衣服，坐在面试等候室里，手里攥着简历，上面写着你的全部经历。HR叫到了你的名字，你深吸一口气走了进去。",
        "tags": ["age:22-26", "loc:office", "category:career"], "type": "choice",
        "choices": [
            {"id": "a", "text": "自信展示", "next_stage": "confident"},
            {"id": "b", "text": "紧张表现", "next_stage": "nervous"},
            {"id": "c", "text": "发挥特长", "next_stage": "special"}
        ],
        "attr_changes": [{"social": 1, "wealth": 1}, {"social": -1}, {"intelligence": 1, "wealth": 1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{"add": ["has_job"], "remove": ["unemployed"]}, {}, {"add": ["has_job"], "remove": ["unemployed"]}],
        "requires": ["age:22-26"], "excludes": ["has_job"], "rarity": "common",
    },
    {
        "id": "evt_mod_008", "title": "创业机会", "content": "一个朋友找到你，说有一个绝佳的创业项目，只需要投入一些启动资金。他描绘了一幅美好的蓝图，但也坦言风险不小。",
        "tags": ["age:22-35", "loc:cafe", "category:career", "stat:wealth>=3"], "type": "choice",
        "choices": [
            {"id": "a", "text": "全押投入", "next_stage": "all_in"},
            {"id": "b", "text": "小额试水", "next_stage": "small_invest"},
            {"id": "c", "text": "婉拒朋友", "next_stage": "decline"}
        ],
        "attr_changes": [{"wealth": -2}, {"wealth": -1}, {"social": -1}],
        "money_changes": [-50000, -10000, 0],
        "state_changes": [{"add": ["entrepreneur"], "remove": ["has_job"]}, {}, {}],
        "requires": ["age:22-35", "attr_wealth_10000"], "excludes": [], "rarity": "rare",
    },
    {
        "id": "evt_mod_009", "title": "健身房奇遇", "content": "你在健身房举铁时，感觉周围人都在看你。镜子里映出你的身形，确实比刚来时壮了不少。旁边有个身材极好的教练朝你走来。",
        "tags": ["age:20-35", "loc:gym", "stat:health>=3"], "type": "choice",
        "choices": [
            {"id": "a", "text": "展示实力", "next_stage": "show_off"},
            {"id": "b", "text": "请教教练", "next_stage": "ask_coach"},
            {"id": "c", "text": "低调离开", "next_stage": "leave"}
        ],
        "attr_changes": [{"appearance": 1, "social": 1}, {"health": 1, "intelligence": 1}, {}],
        "money_changes": [0, -2000, 0],
        "state_changes": [{}, {"add": ["fitness"], "remove": []}, {}],
        "requires": ["age:20-35", "attr_health_3"], "excludes": [], "rarity": "common",
    },
    {
        "id": "evt_mod_010", "title": "相亲大会", "content": "在父母的催促下，你参加了一场相亲大会。大厅里坐满了和你年龄相仿的单身男女，气氛既尴尬又微妙。有个看起来还不错的人朝你微笑。",
        "tags": ["age:25-35", "loc:restaurant", "category:romance", "stat:single"], "type": "choice",
        "choices": [
            {"id": "a", "text": "主动搭话", "next_stage": "approach"},
            {"id": "b", "text": "等对方来", "next_stage": "wait"},
            {"id": "c", "text": "借故离开", "next_stage": "escape"}
        ],
        "attr_changes": [{"social": 1}, {"social": 1}, {"social": -1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{}, {}, {}],
        "requires": ["age:25-35", "single"], "excludes": ["married"], "rarity": "common",
    },
    {
        "id": "evt_mod_011", "title": "买房抉择", "content": "看了大半年的房子，终于有一套你比较满意的。位置还不错，但价格偏高，需要贷款三十年。中介催你赶紧定下来。",
        "tags": ["age:25-40", "loc:realestate", "category:finance", "stat:wealth>=5"], "type": "choice",
        "choices": [
            {"id": "a", "text": "果断入手", "next_stage": "buy_house"},
            {"id": "b", "text": "继续观望", "next_stage": "wait_house"},
            {"id": "c", "text": "买小户型", "next_stage": "small_house"}
        ],
        "attr_changes": [{"wealth": -2, "social": 1}, {}, {"wealth": -1}],
        "money_changes": [-200000, 0, -80000],
        "state_changes": [{"add": ["has_house", "has_loan"], "remove": []}, {}, {"add": ["has_house", "has_loan"], "remove": []}],
        "requires": ["age:25-40", "attr_wealth_100000"], "excludes": ["has_house"], "rarity": "rare",
    },
    {
        "id": "evt_mod_012", "title": "职场晋升", "content": "你在公司兢兢业业干了几年，终于等来了晋升的机会。但竞争对手是老板的亲戚，你的直属领导暗示你要懂得\"表示\"。",
        "tags": ["age:28-40", "loc:office", "category:career"], "type": "choice",
        "choices": [
            {"id": "a", "text": "靠实力争", "next_stage": "merit"},
            {"id": "b", "text": "走关系路", "next_stage": "connections"},
            {"id": "c", "text": "跳槽走人", "next_stage": "job_hop"}
        ],
        "attr_changes": [{"intelligence": 1, "wealth": 1}, {"social": -1, "wealth": 1}, {"social": 1}],
        "money_changes": [0, -5000, 0],
        "state_changes": [{}, {}, {"add": ["job_hopping"], "remove": []}],
        "requires": ["age:28-40", "has_job"], "excludes": [], "rarity": "common",
    },
    {
        "id": "evt_mod_013", "title": "意外之财", "content": "你打开手机，发现银行账户里突然多了一笔钱。仔细一看，是一笔遗忘多年的投资终于有了回报。",
        "tags": ["age:25-50", "loc:home", "category:finance"], "type": "choice",
        "choices": [
            {"id": "a", "text": "投资再赚", "next_stage": "reinvest"},
            {"id": "b", "text": "存起来", "next_stage": "save"},
            {"id": "c", "text": "犒劳自己", "next_stage": "splurge"}
        ],
        "attr_changes": [{"wealth": 1, "intelligence": 1}, {"wealth": 1}, {"appearance": 1, "health": 1}],
        "money_changes": [5000, 5000, -5000],
        "state_changes": [{}, {}, {}],
        "requires": ["age:25-50"], "excludes": [], "rarity": "rare",
    },
    {
        "id": "evt_mod_014", "title": "父母生病", "content": "接到电话，妈妈说爸爸住院了。你赶到医院，看到平时硬朗的父亲躺在病床上，脸色苍白。医生说需要做手术，费用不低。",
        "tags": ["age:25-45", "loc:hospital", "category:family"], "type": "choice",
        "choices": [
            {"id": "a", "text": "全力治疗", "next_stage": "full_treatment"},
            {"id": "b", "text": "保守治疗", "next_stage": "conservative"},
            {"id": "c", "text": "四处借钱", "next_stage": "borrow"}
        ],
        "attr_changes": [{"social": 1, "wealth": -1}, {"health": -1}, {"social": 1}],
        "money_changes": [-50000, -10000, -20000],
        "state_changes": [{}, {}, {"add": ["in_debt"], "remove": []}],
        "requires": ["age:25-45"], "excludes": [], "rarity": "common",
    },
    {
        "id": "evt_mod_015", "title": "中年转型", "content": "你在当前行业做了十几年，突然有一天开始怀疑自己的选择。一个朋友邀请你加入他的新公司，做完全不同的领域。",
        "tags": ["age:35-45", "loc:cafe", "category:career"], "type": "choice",
        "choices": [
            {"id": "a", "text": "冒险转型", "next_stage": "transform"},
            {"id": "b", "text": "坚守本行", "next_stage": "stay"},
            {"id": "c", "text": "兼职尝试", "next_stage": "side_hustle"}
        ],
        "attr_changes": [{"intelligence": 1, "wealth": -1}, {"wealth": 1}, {"intelligence": 1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{}, {}, {}],
        "requires": ["age:35-45", "has_job"], "excludes": [], "rarity": "common",
    },
    {
        "id": "evt_mod_016", "title": "退休生活", "content": "终于到了退休的年纪。同事们给你办了一个欢送会，你的办公桌上摆满了鲜花和祝福卡片。走出公司大门的那一刻，你百感交集。",
        "tags": ["age:55-65", "loc:office", "category:life"], "type": "choice",
        "choices": [
            {"id": "a", "text": "享受生活", "next_stage": "enjoy"},
            {"id": "b", "text": "二次创业", "next_stage": "restart"},
            {"id": "c", "text": "含饴弄孙", "next_stage": "grandchildren"}
        ],
        "attr_changes": [{"health": 1}, {"wealth": 1, "health": -1}, {"social": 1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{"add": ["retired"], "remove": ["has_job"]}, {"add": ["retired", "second_career"], "remove": ["has_job"]}, {"add": ["retired"], "remove": ["has_job"]}],
        "requires": ["age:55-65"], "excludes": ["retired"], "rarity": "common",
    },
    {
        "id": "evt_mod_017", "title": "健康危机", "content": "体检报告出来了，有几项指标严重超标。医生严肃地告诉你，如果不改变生活方式，后果很严重。",
        "tags": ["age:35-60", "loc:hospital", "category:health"], "type": "choice",
        "choices": [
            {"id": "a", "text": "严格自律", "next_stage": "discipline"},
            {"id": "b", "text": "无所谓", "next_stage": "ignore"},
            {"id": "c", "text": "看中医", "next_stage": "tcm"}
        ],
        "attr_changes": [{"health": 2, "wealth": -1}, {"health": -2}, {"health": 1}],
        "money_changes": [0, 0, -3000],
        "state_changes": [{"add": ["health_conscious"], "remove": []}, {}, {}],
        "requires": ["age:35-60", "attr_health_lt_3"], "excludes": [], "rarity": "common",
    },
    {
        "id": "evt_mod_018", "title": "孩子出生", "content": "在产房外焦急等待了几个小时，护士终于推开门说母子平安。你冲进去，看到一个小小的生命躺在那里，眼泪不自觉地流了下来。",
        "tags": ["age:25-38", "loc:hospital", "category:family"], "type": "choice",
        "choices": [
            {"id": "a", "text": "倾注心血", "next_stage": "devote"},
            {"id": "b", "text": "努力赚钱", "next_stage": "earn_more"},
            {"id": "c", "text": "交给长辈", "next_stage": "grandparents"}
        ],
        "attr_changes": [{"social": 2, "wealth": -1}, {"wealth": 2, "social": -1}, {"social": -1}],
        "money_changes": [-20000, 0, -5000],
        "state_changes": [{"add": ["has_child"], "remove": ["childless"]}, {"add": ["has_child"], "remove": ["childless"]}, {"add": ["has_child"], "remove": ["childless"]}],
        "requires": ["age:25-38", "married"], "excludes": ["has_child"], "rarity": "common",
    },
    {
        "id": "evt_mod_019", "title": "孩子上学", "content": "孩子到了上学的年纪，你牵着他的小手走进校门。他回头看你，眼里满是不舍。你挥挥手，心里既欣慰又有些失落。",
        "tags": ["age:30-45", "loc:school", "category:family"], "type": "choice",
        "choices": [
            {"id": "a", "text": "重点培养", "next_stage": "focus_education"},
            {"id": "b", "text": "快乐成长", "next_stage": "happy_growth"},
            {"id": "c", "text": "顺其自然", "next_stage": "natural"}
        ],
        "attr_changes": [{"intelligence": 1, "wealth": -1}, {"social": 1}, {"intelligence": 1}],
        "money_changes": [-10000, 0, 0],
        "state_changes": [{}, {}, {}],
        "requires": ["age:30-45", "has_child"], "excludes": [], "rarity": "common",
    },
    {
        "id": "evt_mod_020", "title": "孩子叛逆期", "content": "孩子进入青春期后，开始跟你顶嘴，摔门，甚至夜不归宿。你坐在客厅里，看着紧闭的房门，不知道该如何是好。",
        "tags": ["age:40-55", "loc:home", "category:family"], "type": "choice",
        "choices": [
            {"id": "a", "text": "严厉管教", "next_stage": "strict"},
            {"id": "b", "text": "耐心沟通", "next_stage": "communicate"},
            {"id": "c", "text": "放任自流", "next_stage": "let_go"}
        ],
        "attr_changes": [{"social": -1, "health": -1}, {"social": 1}, {"social": -1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{}, {}, {}],
        "requires": ["age:40-55", "has_child"], "excludes": [], "rarity": "common",
    },
    {
        "id": "evt_mod_021", "title": "孩子结婚", "content": "孩子终于要结婚了。婚礼上，你看着他幸福的笑容，想起了自己年轻时的样子。岁月如梭，转眼间你也成了别人的父母。",
        "tags": ["age:50-70", "loc:wedding", "category:family"], "type": "choice",
        "choices": [
            {"id": "a", "text": "大力支持", "next_stage": "support"},
            {"id": "b", "text": "量力而行", "next_stage": "moderate"},
            {"id": "c", "text": "简单操办", "next_stage": "simple"}
        ],
        "attr_changes": [{"social": 2}, {"wealth": -1, "social": 1}, {"wealth": 1}],
        "money_changes": [-50000, -20000, -5000],
        "state_changes": [{"add": ["child_married"], "remove": []}, {"add": ["child_married"], "remove": []}, {"add": ["child_married"], "remove": []}],
        "requires": ["age:50-70", "has_child"], "excludes": ["child_married"], "rarity": "common",
    },
    {
        "id": "evt_mod_022", "title": "含饴弄孙", "content": "孙子孙女围着你转，叫着爷爷奶奶。你抱着他们，心里满是幸福。这一生，值了。",
        "tags": ["age:60-80", "loc:home", "category:family"], "type": "choice",
        "choices": [
            {"id": "a", "text": "帮忙带娃", "next_stage": "help_babysit"},
            {"id": "b", "text": "享受天伦", "next_stage": "enjoy_family"},
            {"id": "c", "text": "保持距离", "next_stage": "keep_distance"}
        ],
        "attr_changes": [{"health": -1, "social": 2}, {"social": 2}, {"social": 1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{}, {}, {}],
        "requires": ["age:60-80", "child_married"], "excludes": [], "rarity": "common",
    },
    {
        "id": "evt_mod_death_001", "title": "平静离世", "content": "你躺在病床上，子女们围绕在身边。窗外的阳光洒进来，温暖而安详。你微笑着闭上了眼睛，脑海中闪过这一生最美好的画面。",
        "tags": ["age:70+", "category:death"], "type": "ending",
        "choices": [],
        "attr_changes": [],
        "money_changes": [],
        "state_changes": [],
        "requires": ["age:70+"], "excludes": [], "rarity": "epic",
    },
    {
        "id": "evt_mod_death_002", "title": "意外来世", "content": "谁也没想到，一次普通的出行，竟然成了最后的旅程。你走得太突然，甚至来不及和身边的人说一声再见。",
        "tags": ["age:20-60", "category:death"], "type": "ending",
        "choices": [],
        "attr_changes": [],
        "money_changes": [],
        "state_changes": [],
        "requires": ["age:20-60"], "excludes": [], "rarity": "epic",
    },
    {
        "id": "evt_mod_death_003", "title": "积劳成疾", "content": "多年的过度劳累终于让身体撑不住了。在ICU里，你回想起那些加班到深夜的日子，不禁苦笑。如果能重来，你会不会选择不同的活法？",
        "tags": ["age:40-65", "category:death"], "type": "ending",
        "choices": [],
        "attr_changes": [],
        "money_changes": [],
        "state_changes": [],
        "requires": ["age:40-65", "attr_health_lt_2"], "excludes": [], "rarity": "epic",
    },
    {
        "id": "evt_mod_death_004", "title": "含笑而终", "content": "在自家的老房子里，你坐在最喜欢的摇椅上，看着窗外的夕阳。孙女刚给你端来一杯热茶，你说想小睡一会。就这样，你安详地走了。",
        "tags": ["age:75+", "category:death"], "type": "ending",
        "choices": [],
        "attr_changes": [],
        "money_changes": [],
        "state_changes": [],
        "requires": ["age:75+"], "excludes": [], "rarity": "epic",
    },
    {
        "id": "evt_mod_death_005", "title": "壮志未酬", "content": "你倒在了一个普通的工作日。桌上还放着未完成的项目方案，电脑屏幕上是一封没来得及发送的邮件。你还有太多事没做完。",
        "tags": ["age:30-55", "category:death"], "type": "ending",
        "choices": [],
        "attr_changes": [],
        "money_changes": [],
        "state_changes": [],
        "requires": ["age:30-55", "attr_health_lt_2"], "excludes": [], "rarity": "epic",
    },
]

# 仙侠世界事件列表
# 包含修仙世界中的拜师、试炼、突破、天劫等事件，以及修仙世界的死亡结局
XIANXIA_EVENTS = [
    {
        "id": "evt_xxx_001", "title": "拜入宗门", "content": "一位云游的宗门长老路过你所在的村庄，感受到了你体内的灵气波动。他停下脚步，仔细端详了你一番，眼中闪过一丝惊讶。",
        "tags": ["age:6-10", "loc:village", "category:cultivation"], "type": "choice",
        "choices": [
            {"id": "a", "text": "跪拜求师", "next_stage": "beg_teacher"},
            {"id": "b", "text": "犹豫不决", "next_stage": "hesitate"},
            {"id": "c", "text": "拒绝离去", "next_stage": "refuse"}
        ],
        "attr_changes": [{"intelligence": 1, "luck": 1}, {}, {"luck": -1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{"add": ["in_sect"], "remove": []}, {}, {}],
        "requires": ["age:6-10"], "excludes": ["in_sect"], "rarity": "common",
    },
    {
        "id": "evt_xxx_002", "title": "宗门试炼", "content": "每五年一次的宗门试炼开始了。你需要独自进入试炼秘境，在三天内猎杀足够数量的妖兽才能通过。秘境入口处，师兄师姐们有的摩拳擦掌，有的面露惧色。",
        "tags": ["age:12-18", "loc:secret_realm", "category:cultivation"], "type": "choice",
        "choices": [
            {"id": "a", "text": "正面硬刚", "next_stage": "head_on"},
            {"id": "b", "text": "智取偷袭", "next_stage": "ambush"},
            {"id": "c", "text": "躲避保命", "next_stage": "hide"}
        ],
        "attr_changes": [{"strength": 1, "health": -1}, {"intelligence": 1, "strength": 1}, {}],
        "money_changes": [0, 0, 0],
        "state_changes": [{}, {}, {}],
        "requires": ["age:12-18", "in_sect"], "excludes": [], "rarity": "common",
    },
    {
        "id": "evt_xxx_003", "title": "发现秘境", "content": "在一次采药途中，你不小心跌入了一个隐蔽的山洞。洞壁上闪烁着奇异的符文，空气中弥漫着浓郁的灵气。深处似乎有什么东西在召唤你。",
        "tags": ["age:10-25", "loc:wild", "category:adventure"], "type": "choice",
        "choices": [
            {"id": "a", "text": "深入探索", "next_stage": "explore"},
            {"id": "b", "text": "做好标记", "next_stage": "mark"},
            {"id": "c", "text": "立即撤离", "next_stage": "flee"}
        ],
        "attr_changes": [{"intelligence": 2, "luck": -1}, {"intelligence": 1}, {"luck": 1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{"add": ["found_secret"], "remove": []}, {}, {}],
        "requires": ["age:10-25"], "excludes": [], "rarity": "rare",
    },
    {
        "id": "evt_xxx_004", "title": "突破瓶颈", "content": "你修炼到了一个关键的瓶颈。盘膝打坐已经三天三夜，丹田中的灵力越来越躁动。要么一举突破，要么走火入魔。",
        "tags": ["age:15-50", "loc:cave", "category:cultivation"], "type": "choice",
        "choices": [
            {"id": "a", "text": "全力冲击", "next_stage": "breakthrough"},
            {"id": "b", "text": "稳扎稳打", "next_stage": "steady"},
            {"id": "c", "text": "借助丹药", "next_stage": "pill"}
        ],
        "attr_changes": [{"intelligence": 2, "health": -1}, {"intelligence": 1}, {"intelligence": 1, "health": 1}],
        "money_changes": [0, 0, -1000],
        "state_changes": [{}, {}, {}],
        "requires": ["age:15-50", "in_sect"], "excludes": [], "rarity": "common",
    },
    {
        "id": "evt_xxx_005", "title": "天劫降临", "content": "天空突然乌云密布，一道道紫色闪电在云层中翻滚。你的突破引来了天劫！方圆百里的灵气都在疯狂涌动，这是修仙者最危险也最关键的时刻。",
        "tags": ["age:30-60", "loc:mountain", "category:cultivation"], "type": "choice",
        "choices": [
            {"id": "a", "text": "硬抗天劫", "next_stage": "face_tribulation"},
            {"id": "b", "text": "引雷入体", "next_stage": "absorb_lightning"},
            {"id": "c", "text": "借助法宝", "next_stage": "use_artifact"}
        ],
        "attr_changes": [{"health": -2, "strength": 2}, {"health": -1, "intelligence": 2, "strength": 1}, {"health": -1, "strength": 1}],
        "money_changes": [0, 0, -5000],
        "state_changes": [{"add": ["tribulation_survivor"], "remove": []}, {"add": ["lightning_body", "tribulation_survivor"], "remove": []}, {}],
        "requires": ["age:30-60"], "excludes": [], "rarity": "epic",
    },
    {
        "id": "evt_xxx_006", "title": "邪修入侵", "content": "深夜，一股邪气突然笼罩了整个宗门。山门结界剧烈颤抖，远处传来爆炸声和惨叫声。你从睡梦中惊醒，发现外面已经乱成一团。",
        "tags": ["age:15-40", "loc:sect", "category:conflict"], "type": "choice",
        "choices": [
            {"id": "a", "text": "迎敌战斗", "next_stage": "fight"},
            {"id": "b", "text": "保护弟子", "next_stage": "protect"},
            {"id": "c", "text": "趁乱搜刮", "next_stage": "loot"}
        ],
        "attr_changes": [{"strength": 1, "health": -1}, {"social": 1}, {"wealth": 1, "luck": -1}],
        "money_changes": [0, 0, 5000],
        "state_changes": [{}, {}, {"add": ["opportunist"], "remove": []}],
        "requires": ["age:15-40", "in_sect"], "excludes": [], "rarity": "rare",
    },
    {
        "id": "evt_xxx_death_001", "title": "寿元耗尽", "content": "你盘坐在洞府之中，感受着体内最后一丝灵力消散。窗外云海翻涌，宛如你漫长的一生。你微微一笑，化为一道流光消散于天地之间。",
        "tags": ["age:80+", "category:death"], "type": "ending",
        "choices": [],
        "attr_changes": [],
        "money_changes": [],
        "state_changes": [],
        "requires": ["age:80+"], "excludes": [], "rarity": "epic",
    },
    {
        "id": "evt_xxx_death_002", "title": "走火入魔", "content": "强行突破的代价来了。你的灵力失控，经脉寸寸断裂，识海中的心魔彻底爆发。你发出一声不甘的怒吼，身形在灵力暴走中灰飞烟灭。",
        "tags": ["age:15-60", "category:death"], "type": "ending",
        "choices": [],
        "attr_changes": [],
        "money_changes": [],
        "state_changes": [],
        "requires": ["age:15-60", "attr_health_lt_2"], "excludes": [], "rarity": "epic",
    },
    {
        "id": "evt_xxx_death_003", "title": "渡劫失败", "content": "第九道天劫的威能远超你的想象。你的护体法宝碎裂，肉身在雷光中逐渐崩解。你抬头望天，眼中满是不甘。也许下一世，你终能越过这道坎。",
        "tags": ["age:30-70", "category:death"], "type": "ending",
        "choices": [],
        "attr_changes": [],
        "money_changes": [],
        "state_changes": [],
        "requires": ["age:30-70", "attr_health_lt_3"], "excludes": [], "rarity": "epic",
    },
    {
        "id": "evt_xxx_death_004", "title": "与敌同归于尽", "content": "面对那个纠缠了你一生的宿敌，你选择了最壮烈的方式。你引爆了体内全部灵力，与对方一起化为齑粉。这一战，将载入修仙史的史册。",
        "tags": ["age:20-70", "category:death"], "type": "ending",
        "choices": [],
        "attr_changes": [],
        "money_changes": [],
        "state_changes": [],
        "requires": ["age:20-70", "destined_rival"], "excludes": [], "rarity": "epic",
    },
    {
        "id": "evt_xxx_death_005", "title": "白日飞升", "content": "你的修为终于达到了巅峰。万道金光从天而降，仙乐飘飘，天门大开。你回首看了一眼人间的山川河流，然后踏上祥云，飞升而去。",
        "tags": ["age:50+", "category:death"], "type": "ending",
        "choices": [],
        "attr_changes": [],
        "money_changes": [],
        "state_changes": [],
        "requires": ["age:50+", "attr_intelligence_8"], "excludes": [], "rarity": "epic",
    },
]

# 八字命理世界事件列表
# 包含命理主题的运势事件，如贵人出现、流年不利等，以及命理世界的死亡结局
BAZI_EVENTS = [
    {
        "id": "evt_bzi_001", "title": "命理初现", "content": "一位路过的算命先生盯着你看了许久，拉住你母亲说：\"这孩子命格不凡，日后必成大器。\"母亲将信将疑，但心里很高兴。",
        "tags": ["age:5-8", "loc:street", "category:fate"], "type": "choice",
        "choices": [
            {"id": "a", "text": "深信不疑", "next_stage": "believe"},
            {"id": "b", "text": "半信半疑", "next_stage": "doubt"},
            {"id": "c", "text": "完全不信", "next_stage": "disbelieve"}
        ],
        "attr_changes": [{"intelligence": 1}, {}, {"intelligence": 1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{"add": ["fate_believer"], "remove": []}, {}, {}],
        "requires": ["age:5-8"], "excludes": [], "rarity": "common",
    },
    {
        "id": "evt_bzi_002", "title": "流年不利", "content": "今年诸事不顺，先是考试失利，接着又生了一场病，连走路都能摔跤。长辈们说这是犯太岁了。",
        "tags": ["age:10-18", "loc:home", "category:fate"], "type": "choice",
        "choices": [
            {"id": "a", "text": "求神拜佛", "next_stage": "pray"},
            {"id": "b", "text": "改运法事", "next_stage": "ritual"},
            {"id": "c", "text": "逆天而行", "next_stage": "defy"}
        ],
        "attr_changes": [{"luck": 1, "wealth": -1}, {"luck": 1, "wealth": -1}, {"intelligence": 1, "luck": -1}],
        "money_changes": [-500, -2000, 0],
        "state_changes": [{}, {}, {"add": ["defiant"], "remove": []}],
        "requires": ["age:10-18"], "excludes": [], "rarity": "common",
    },
    {
        "id": "evt_bzi_003", "title": "贵人出现", "content": "在你最困难的时候，一个素不相识的人向你伸出了援手。事后你找人算了八字，发现对方正是你命中的贵人。",
        "tags": ["age:18-35", "loc:street", "category:fate"], "type": "choice",
        "choices": [
            {"id": "a", "text": "结交深交", "next_stage": "befriend"},
            {"id": "b", "text": "感恩离去", "next_stage": "thankful"},
            {"id": "c", "text": "警惕防备", "next_stage": "cautious"}
        ],
        "attr_changes": [{"social": 2, "wealth": 1}, {"social": 1}, {"social": -1}],
        "money_changes": [0, 0, 0],
        "state_changes": [{"add": ["has_patron"], "remove": []}, {}, {}],
        "requires": ["age:18-35", "noble_person"], "excludes": [], "rarity": "rare",
    },
    {
        "id": "evt_bzi_death_001", "title": "命数已尽", "content": "你躺在病床上，回想起算命先生当年的话：\"你的寿数，尽在这一年。\"一切果然如他所言。你平静地闭上了眼睛，接受了自己的命运。",
        "tags": ["age:60+", "category:death"], "type": "ending",
        "choices": [],
        "attr_changes": [],
        "money_changes": [],
        "state_changes": [],
        "requires": ["age:60+"], "excludes": [], "rarity": "epic",
    },
    {
        "id": "evt_bzi_death_002", "title": "逆天改命", "content": "你用尽一切方法想要改变自己的命运，但天命不可违。在生命的最后一刻，你终于明白：命运从来都不是用来改变的，而是用来接受的。",
        "tags": ["age:30-60", "category:death"], "type": "ending",
        "choices": [],
        "attr_changes": [],
        "money_changes": [],
        "state_changes": [],
        "requires": ["age:30-60", "defiant"], "excludes": [], "rarity": "epic",
    },
]

# 所有世界线事件的总字典，按世界类型索引
ALL_EVENTS = {
    "modern": MODERN_EVENTS,
    "xianxia": XIANXIA_EVENTS,
    "bazi": BAZI_EVENTS,
}


def _enrich_events():
    """为所有事件补充 era 字段：死亡类事件设为 'any'（不限时代），其余默认为 'era:2020s'"""
    for world, events in ALL_EVENTS.items():
        for event in events:
            event.setdefault("era", "era:2020s")
            tags = event.get("tags", [])
            for tag in tags:
                if tag.startswith("category:death"):
                    event["era"] = "any"
                    break
    return ALL_EVENTS


_enrich_events()
