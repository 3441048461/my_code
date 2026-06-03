import random

# ============================================================
#  配置参数
# ============================================================
P5_BASE = 0.006        # 5星基础概率 0.6%
P4 = 0.051             # 4星概率 5.1%
P3 = 1 - P5_BASE - P4  # 3星概率 94.3%

SOFT_PITY_START = 73   # 软保底起始抽数（第73抽）
SOFT_PITY_INC = 0.06   # 软保底每抽概率增量 +6%
HARD_PITY = 90         # 硬保底：第90抽必出5星

CR_BASE_PROB = 0.00018       # 捕获明光基础触发率 0.018%
CR_GUARANTEE_LOSSES = 3      # 连续3次小保底歪了 → 下次必触发捕获明光


# ============================================================
#  5星概率函数（含软保底）
# ============================================================
def five_star_prob(pity):
    """
    给定当前 pity（距上次5星的抽数，≥1），返回抽到5星的概率。
    第 1~72 抽: 0.6%
    第 73 抽起: 每抽 +6%，直至 100%
    第 90 抽: 100%（硬保底）
    """
    if pity >= HARD_PITY:
        return 1.0
    if pity >= SOFT_PITY_START:
        # pity=73 → +6%, pity=74 → +12%, ...
        return min(1.0, P5_BASE + SOFT_PITY_INC * (pity - SOFT_PITY_START + 1))
    return P5_BASE


# ============================================================
#  解析计算：5星期望抽数（含软保底）
# ============================================================
def analytical_5star_expectation():
    """数值求精确的5星期望抽数（考虑软保底递增概率）"""
    E = 0.0
    surv = 1.0                     # 至今未出5星的概率
    for k in range(1, HARD_PITY + 1):
        p = five_star_prob(k)
        prob_at_k = p * surv       # 恰好在第 k 抽出5星的概率
        E += k * prob_at_k
        surv *= (1 - p)
    return E


# ============================================================
#  蒙特卡洛模拟：长序列 → 稳态期望
# ============================================================
def monte_carlo_expectation(num_5stars=300000):
    """
    生成足够长的抽卡序列，统计稳态下的各项期望值。
    返回 dict:
      - avg_5star:      5星期望抽数
      - avg_rateup:     当期UP期望抽数
      - p_rateup_ovr:   5星中当期UP的综合比例
      - p_rateup_5050:  非保底(小保底)5星中获得当期UP的比例（含明光）
      - cr_trigger_rate: 捕获明光触发比例（占小保底的比例）
    """
    pity = 0
    last_was_standard = False    # 上一个5星是常驻？→ 下一个5星必UP（大保底）
    cr_counter = 0               # 连续小保底"歪"的次数（用于捕获明光保底）
    total_pulls = 0

    five_star_count = 0
    rate_up_count = 0
    five_star_pulls = []         # 记录每个5星的总抽数

    # 额外统计
    non_guaranteed_count = 0     # 小保底（非必UP）次数
    non_guaranteed_rateup = 0    # 小保底中获得当期UP的次数
    cr_trigger_count = 0         # 捕获明光触发次数

    while five_star_count < num_5stars:
        total_pulls += 1
        pity += 1

        # -- 判断稀有度 --
        p5 = five_star_prob(pity)
        r = random.random()
        if r < p5:
            rarity = 5
        elif r < p5 + P4:
            rarity = 4
        else:
            rarity = 3

        # -- 抽出5星 --
        if rarity == 5:
            five_star_count += 1
            five_star_pulls.append(total_pulls)

            # ----- 判断 UP / 常驻 -----
            if last_was_standard:
                # 大保底：必定当期UP
                is_rate_up = True
                is_cr = False
            else:
                # 小保底（非必UP）
                non_guaranteed_count += 1

                # 检查捕获明光
                if cr_counter >= CR_GUARANTEE_LOSSES:
                    # 连续歪3次 → 必触发捕获明光
                    is_cr = True
                    is_rate_up = True
                    cr_counter = 0
                elif random.random() < CR_BASE_PROB:
                    # 随机触发捕获明光
                    is_cr = True
                    is_rate_up = True
                    cr_counter = 0
                else:
                    # 正常 50/50
                    is_cr = False
                    if random.random() < 0.5:
                        is_rate_up = True
                        cr_counter = 0         # 小保底赢了，重置计数
                    else:
                        is_rate_up = False
                        cr_counter += 1        # 小保底歪了

                if is_rate_up:
                    non_guaranteed_rateup += 1

            if is_rate_up:
                rate_up_count += 1
            if is_cr:
                cr_trigger_count += 1

            last_was_standard = not is_rate_up
            pity = 0

    # 统计平均间隔
    intervals = [five_star_pulls[0]]
    for i in range(1, len(five_star_pulls)):
        intervals.append(five_star_pulls[i] - five_star_pulls[i - 1])

    return {
        "avg_5star": sum(intervals) / len(intervals),
        "avg_rateup": total_pulls / rate_up_count if rate_up_count else float("inf"),
        "p_rateup_ovr": rate_up_count / five_star_count,
        "p_rateup_5050": (non_guaranteed_rateup / non_guaranteed_count
                          if non_guaranteed_count else 0),
        "cr_trigger_rate": (cr_trigger_count / non_guaranteed_count
                            if non_guaranteed_count else 0),
    }


# ============================================================
#  单次抽卡模拟（用户输入抽数）
# ============================================================
def simulate_pulls(num_pulls):
    """
    返回: (five_star_list, four_count, three_count, cr_count)
      five_star_list: [(总抽数, 距上次5星抽数, "当期UP"|"常驻", 备注), ...]
    """
    pity = 0
    last_was_standard = False
    cr_counter = 0
    five_star_list = []
    four_count = 0
    three_count = 0
    cr_count = 0

    for i in range(1, num_pulls + 1):
        pity += 1

        p5 = five_star_prob(pity)
        r = random.random()
        if r < p5:
            rarity = 5
        elif r < p5 + P4:
            rarity = 4
        else:
            rarity = 3

        if rarity == 5:
            note = ""

            if last_was_standard:
                is_rate_up = True
                note = "大保底"
            else:
                if cr_counter >= CR_GUARANTEE_LOSSES:
                    is_rate_up = True
                    cr_counter = 0
                    cr_count += 1
                    note = "捕获明光(保底)"
                elif random.random() < CR_BASE_PROB:
                    is_rate_up = True
                    cr_counter = 0
                    cr_count += 1
                    note = "捕获明光(随机)"
                else:
                    if random.random() < 0.5:
                        is_rate_up = True
                        cr_counter = 0
                        note = "小保底赢"
                    else:
                        is_rate_up = False
                        cr_counter += 1
                        note = "小保底歪"

            ptype = "当期UP" if is_rate_up else "常驻"
            five_star_list.append((i, pity, ptype, note))
            last_was_standard = not is_rate_up
            pity = 0
        elif rarity == 4:
            four_count += 1
        else:
            three_count += 1

    return five_star_list, four_count, three_count, cr_count


# ============================================================
#  主程序
# ============================================================
def main():
    print("=" * 66)
    print("  抽 卡 模 拟 器  v2.0")
    print("=" * 66)
    # print(f"  5星基础 {P5_BASE*100:.1f}%  |  4星 {P4*100:.1f}%  |  3星 {P3*100:.1f}%")
    # print(f"  软保底: 第{SOFT_PITY_START}抽起每抽+{SOFT_PITY_INC*100:.0f}%  |  硬保底: 第{HARD_PITY}抽")
    # print(f"  大保底: 常驻后下一5星必UP  |  捕获明光: {CR_BASE_PROB*100:.3f}% 基础触发")
    # print(f"  连续 {CR_GUARANTEE_LOSSES} 次小保底歪 → 下次必触发捕获明光")
    # print()

    # # --- 期望值 ---
    # analytical_E = analytical_5star_expectation()
    # print(f"[解析] 5星期望抽数（含软保底）: {analytical_E:.4f} 抽")

    # print("正在进行蒙特卡洛模拟 (30万次5星样本)...", end=" ", flush=True)
    # stats = monte_carlo_expectation(300000)
    # print("完成\n")
    # print(f"[模拟] 5星期望抽数:           {stats['avg_5star']:.4f} 抽")
    # print(f"[模拟] 当期UP期望抽数:        {stats['avg_rateup']:.4f} 抽")
    # print(f"[模拟] 5星中UP综合比例:       {stats['p_rateup_ovr']*100:.2f}%")
    # print(f"[模拟] 小保底(非必UP)获UP率:   {stats['p_rateup_5050']*100:.2f}%  (含捕获明光)")
    # print(f"[模拟] 捕获明光占小保底比例:   {stats['cr_trigger_rate']*100:.4f}%")
    # print()

    # --- 用户输入 ---
    while True:
        try:
            s = input("请输入投入的抽数 (q 退出): ").strip()
            if s.lower() == "q":
                print("再见！")
                return
            num_pulls = int(s)
            if num_pulls <= 0:
                print("请输入正整数！")
                continue
            break
        except ValueError:
            print("请输入有效的整数！")

    # --- 执行抽卡 ---
    results, four_count, three_count, cr_count = simulate_pulls(num_pulls)

    print()
    print("=" * 66)
    print(f"  投入 {num_pulls} 抽 — 结果")
    print("=" * 66)
    rate_up_count = sum(1 for _, _, t, _ in results if t == "当期UP")
    standard_count = len(results) - rate_up_count

    print(f"  5星: {len(results)} 个  |  4星: {four_count} 个  |  3星: {three_count} 个")
    print(f"  当期UP: {rate_up_count}  |  常驻: {standard_count}  |  捕获明光触发: {cr_count} 次")
    print()

    if results:
        print(f"  {'序号':<4} {'抽数':<6} {'距上次':<7} {'类型':<8} {'备注'}")
        print("  " + "-" * 52)
        for idx, (pull_num, pity, ptype, note) in enumerate(results, 1):
            tag = "★" if ptype == "当期UP" else " "
            print(f"  {idx:<4} {pull_num:<6} {pity:<7} {tag}{ptype:<7} {note}")
    else:
        print("  很遗憾，没有抽到5星。")

    # --- 额外统计 ---
    if results:
        intervals = [results[0][1]]
        for i in range(1, len(results)):
            intervals.append(results[i][1])
        avg_interval = sum(intervals) / len(intervals)

        # 统计小保底（非大保底）情况
        non_guaranteed = [(pn, pt, n) for pn, _, pt, n in results
                          if "大保底" not in n]
        ng_wins = sum(1 for _, pt, _ in non_guaranteed if pt == "当期UP")

        print()
        print(f"  本次平均出货间隔: {avg_interval:.1f} 抽")
        if non_guaranteed:
            print(f"  小保底次数: {len(non_guaranteed)}  |  "
                  f"其中UP: {ng_wins} ({ng_wins/len(non_guaranteed)*100:.1f}%)")


if __name__ == "__main__":
    main()
