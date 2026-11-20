# signals.py
import pandas as pd
import os
import config
from datetime import datetime, timezone, timedelta
from forward_log import (
    compute_signal_stats,
    compute_directional_stats,
    compute_book_stats,
    compute_tier_breakdown,
    compute_rolling_stats,
    compute_streak_and_last_n,
    compute_trap_stats,
)

try:
    from zoneinfo import ZoneInfo
    CT_TZ = ZoneInfo("America/Chicago")
except Exception:
    CT_TZ = timezone(timedelta(hours=-6))


def _format_ct_time(utc_str):
    try:
        dt = pd.to_datetime(utc_str, utc=True)
        return dt.astimezone(CT_TZ).strftime("%I:%M %p").lstrip("0") + " CT"
    except Exception:
        return "TBD"


def _tier_badge(prob):
    if prob >= 0.60:
        return "🔥🔥"
    elif prob >= 0.575:
        return "⚡"
    return "✅"


def _breakeven_american(prob):
    if prob <= 0.50 or prob >= 0.99:
        return ""
    odds = int(round((100.0 * prob) / (1.0 - prob)))
    return f"-{odds}"


def _compact_score(exp_str):
    try:
        parts = str(exp_str).split(" - ")
        a_val = float(parts[0].strip().split()[-1])
        h_val = float(parts[1].strip().split()[-1])
        return f"{a_val:.1f}–{h_val:.1f}"
    except Exception:
        return "-"


def _format_goalie_cell(goalie_str, gsax):
    s = str(goalie_str)
    if "(" in s:
        name = s.split("(")[0].strip()
        status = s.split("(")[1].replace(")", "").strip().upper()
    else:
        name, status = s.strip(), "UNKNOWN"

    if status == "CONFIRMED":
        dot = "🟢"
    elif status == "PROJECTED":
        dot = "🟡"
    else:
        dot = "⚪"

    return f"{dot} {name} ({gsax:+.2f})"


def _get_b2b_teams(target_date_str):
    b2b = set()
    try:
        yesterday = (datetime.strptime(target_date_str, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
        sched_path = os.path.join(config.DATA_DIR, "schedule.csv")
        if os.path.exists(sched_path):
            sched = pd.read_csv(sched_path)
            sched["gd"] = pd.to_datetime(sched["game_date"], errors="coerce").dt.strftime("%Y-%m-%d")
            yest = sched[sched["gd"] == yesterday]
            b2b.update(yest["away_team"].dropna().astype(str))
            b2b.update(yest["home_team"].dropna().astype(str))
    except Exception:
        pass
    return b2b


def _build_record_summary_lines():
    graded_path = os.path.join(config.DATA_DIR, "graded_predictions.csv")
    if not os.path.exists(graded_path):
        return []
    try:
        m = pd.read_csv(graded_path)
        if m.empty:
            return []
        stats = compute_signal_stats(m, "over_55_pct", "under_65_pct")
        if not stats:
            return []
        cw, cl, cp = stats["combined"]
        ow, ol, op = stats["o55"]
        uw, ul, up = stats["u65"]

        lines = [
            f"## 🏆 Live Forward Record ({stats['n_games']} Graded Games)",
            f"- **All-Time Pure xG (>55%):** **{cw}-{cl} ({cp}%)** *(Over 5.5: {ow}-{ol} {op}% | Under 6.5: {uw}-{ul} {up}%)*",
        ]

        dir_stats = compute_directional_stats(m, "over_55_pct", "under_65_pct")
        if dir_stats:
            dw, dl, dp = dir_stats["combined"]
            dow, dol = dir_stats["o"]
            duw, dul = dir_stats["u"]
            lines.append(f"- **Pure Directional (No Toss-Ups):** **{dw}-{dl} ({dp}%)** *(Over: {dow}-{dol} | Under: {duw}-{dul})*")

        bk_ver = compute_book_stats(m, verified_only=True)
        bk_all = compute_book_stats(m, verified_only=False)
        if bk_ver:
            lines.append(f"- **💎 Verified vs. Book Line (>55%):** **{bk_ver['w']}-{bk_ver['l']} ({bk_ver['pct']}%)** *({bk_ver['n_games']} games)*")
        elif bk_all:
            lines.append(f"- **💎 Record vs. Book Line (>55%):** **{bk_all['w']}-{bk_all['l']} ({bk_all['pct']}%)** *({bk_all['n_games']} games)*")

        r7 = compute_rolling_stats(m, days=7)
        streak_info = compute_streak_and_last_n(m, n=10)
        momentum_parts = []
        if r7 and r7.get("combined"):
            rw, rl, rp = r7["combined"]
            momentum_parts.append(f"**Last 7 Days:** {rw}-{rl} ({rp}%)")
        if streak_info:
            lnw, lnl, lnp, lnn = streak_info["last_n"]
            momentum_parts.append(f"**Last {lnn}:** {lnw}-{lnl} ({lnp}%)")
            momentum_parts.append(f"**Streak:** {streak_info['streak']}")
        if momentum_parts:
            lines.append("- " + " | ".join(momentum_parts))

        if "goalies_verified" in m.columns:
            g_df = m[m["goalies_verified"].astype(str).str.lower() == "true"]
            if not g_df.empty:
                gs = compute_signal_stats(g_df, "over_55_goalie_pct", "under_65_goalie_pct")
                if gs:
                    gw, gl, gp = gs["combined"]
                    trap_txt = ""
                    ts = compute_trap_stats(g_df)
                    if ts:
                        ots, ott = ts["over_traps"]
                        bwon, btot = ts["boosts"]
                        t_parts = []
                        if ott > 0:
                            t_parts.append(f"Traps Defused: {ots}/{ott}")
                        if btot > 0:
                            t_parts.append(f"Boosts Won: {bwon}/{btot}")
                        if t_parts:
                            trap_txt = " *(" + " | ".join(t_parts) + ")*"
                    lines.append(f"- **Verified Goalie-Adjusted ({gs['n_games']} games):** **{gw}-{gl} ({gp}%)**{trap_txt}")

        tiers = compute_tier_breakdown(m, "over_55_pct", "under_65_pct")
        if tiers:
            lines += [
                "",
                "| Signal Strength Tier (Pure xG) | Record | Win % | Expected % |",
                "|:---|:---:|:---:|:---:|",
            ]
            for t in tiers:
                lines.append(f"| {t['label']} | {t['w']}-{t['l']} | **{t['win_pct']}%** | {t['exp_pct']}% |")

        latest_date = str(m["game_date"].max())
        recap = m[m["game_date"].astype(str) == latest_date]
        if not recap.empty:
            rw, rl = 0, 0
            recap_bullets = []
            for _, r in recap.iterrows():
                act = float(r["actual_total_goals"])
                o55_v = float(r["over_55_pct"])
                u65_v = float(r["under_65_pct"])
                fair_v = float(r["fair_total"])
                sigs = []
                if o55_v > 0.55:
                    hit = act > 5.5
                    if hit: rw += 1
                    else: rl += 1
                    sigs.append(f"O5.5 ({round(o55_v*100,1)}%) {'✅' if hit else '❌'}")
                if u65_v > 0.55:
                    hit = act < 6.5
                    if hit: rw += 1
                    else: rl += 1
                    sigs.append(f"U6.5 ({round(u65_v*100,1)}%) {'✅' if hit else '❌'}")
                sig_txt = " | ".join(sigs) if sigs else "No >55% signal"

                g_note = ""
                if str(r.get("goalies_verified", "")).lower() == "true":
                    gf = float(r["fair_total_goalie"])
                    if abs(gf - fair_v) >= 0.05:
                        g_note = f" *(🔒 Goalie Adj: {gf:.2f})*"
                bk_val = pd.to_numeric(r.get("book_line"), errors="coerce")
                bk_note = f" | Book: {bk_val}" if pd.notna(bk_val) else ""
                recap_bullets.append(f"- **{r['away_team']} @ {r['home_team']}** | Base: {fair_v:.2f}{g_note}{bk_note} | Final: **{int(act)}** | {sig_txt}")

            rpct = round(rw / (rw + rl) * 100, 1) if (rw + rl) > 0 else 0.0
            lines += [
                "",
                "<details>",
                f"<summary>📅 Latest Slate ({latest_date} Pure xG): <strong>{rw}-{rl} ({rpct}%)</strong> — Tap to expand</summary>",
                "",
            ] + recap_bullets + ["", "</details>"]

        lines.append("")
        return lines
    except Exception:
        return []


def _build_tomorrow_lookahead(df_all, tomorrow_str):
    df_tom = df_all[df_all["date"] == tomorrow_str].copy()
    if df_tom.empty:
        return []

    b2b_tom = _get_b2b_teams(tomorrow_str)
    lines = [
        "",
        "<details>",
        f"<summary>🔮 Tomorrow's Early Lookahead ({tomorrow_str} — {len(df_tom)} Games) — Tap to expand</summary>",
        "",
        "*Early pure xG baseline (before tomorrow's goalie news):*",
        "",
    ]

    leans = []
    neutral = []
    for _, r in df_tom.iterrows():
        o55 = float(r["over_55_pct"])
        u65 = float(r["under_65_pct"])
        b2b_tags = []
        if str(r["away"]) in b2b_tom:
            b2b_tags.append(f"{r['away']} B2B")
        if str(r["home"]) in b2b_tom:
            b2b_tags.append(f"{r['home']} B2B")
        b2b_str = f" *(🔋 {', '.join(b2b_tags)})*" if b2b_tags else ""
        exp_sc = r.get("expected_score", "")
        sc_str = f" | Proj: {exp_sc}" if exp_sc else ""

        bk = pd.to_numeric(r.get("book_line"), errors="coerce")
        if pd.notna(bk):
            bo = float(r.get("book_over_pct", 0.5))
            bu = float(r.get("book_under_pct", 0.5))
            if bo > 0.55:
                txt = (
                    f"- {_tier_badge(bo)} *Over {bk}:* **{r['away']} @ {r['home']}** "
                    f"({r['puck_drop_ct']}) | Model: {r['fair_total']} vs Book {bk} "
                    f"(**{round(bo*100, 1)}%**){sc_str}{b2b_str}"
                )
                leans.append((bo, txt))
            elif bu > 0.55:
                txt = (
                    f"- {_tier_badge(bu)} *Under {bk}:* **{r['away']} @ {r['home']}** "
                    f"({r['puck_drop_ct']}) | Model: {r['fair_total']} vs Book {bk} "
                    f"(**{round(bu*100, 1)}%**){sc_str}{b2b_str}"
                )
                leans.append((bu, txt))
            else:
                neutral.append(f"{r['away']} @ {r['home']} ({r['fair_total']} vs {bk})")
        else:
            if o55 > 0.55 and u65 <= 0.55:
                txt = (
                    f"- {_tier_badge(o55)} *Over 5.5:* **{r['away']} @ {r['home']}** "
                    f"({r['puck_drop_ct']}) | Base: {r['fair_total']} "
                    f"(**{round(o55*100, 1)}%**){sc_str}{b2b_str}"
                )
                leans.append((o55, txt))
            elif u65 > 0.55 and o55 <= 0.55:
                txt = (
                    f"- {_tier_badge(u65)} *Under 6.5:* **{r['away']} @ {r['home']}** "
                    f"({r['puck_drop_ct']}) | Base: {r['fair_total']} "
                    f"(**{round(u65*100, 1)}%**){sc_str}{b2b_str}"
                )
                leans.append((u65, txt))
            else:
                neutral.append(f"{r['away']} @ {r['home']} ({r['fair_total']})")

    leans.sort(key=lambda x: x[0], reverse=True)
    for _, txt in leans:
        lines.append(txt)
    if neutral:
        lines.append(f"- *No Clear Edge / Toss-Ups:* {', '.join(neutral)}")

    lines += ["", "</details>"]
    return lines


def generate_signals_report():
    try:
        proj_path = os.path.join(config.DATA_DIR, "projections.csv")
        if not os.path.exists(proj_path):
            return {"status": "YELLOW", "error": "No projections.csv found."}

        df_all = pd.read_csv(proj_path, dtype={"game_id": str})
        if df_all.empty:
            return {"status": "YELLOW", "error": "projections.csv is empty."}

        sched_path = os.path.join(config.DATA_DIR, "schedule.csv")
        if os.path.exists(sched_path):
            sched = pd.read_csv(sched_path, dtype={"game_id": str})
            df_all = df_all.merge(
                sched[["game_id", "start_time_utc"]].drop_duplicates("game_id"),
                on="game_id", how="left"
            )
            df_all["puck_drop_ct"] = df_all["start_time_utc"].apply(_format_ct_time)
        else:
            df_all["puck_drop_ct"] = "TBD"

        us_now = datetime.now(timezone.utc) - timedelta(hours=12)
        today = us_now.strftime("%Y-%m-%d")
        tomorrow = (us_now + timedelta(days=1)).strftime("%Y-%m-%d")
        now_ct = datetime.now(timezone.utc).astimezone(CT_TZ).strftime("%b %d, %I:%M %p").lstrip("0") + " CT"

        b2b_teams = _get_b2b_teams(today)
        df = df_all[df_all["date"] == today].copy()

        source_path = os.path.join(config.DATA_DIR, "goalie_source.txt")
        goalie_source_msg = "🟡 Empirical Baseline Seed"
        if os.path.exists(source_path):
            with open(source_path, "r", encoding="utf-8") as sf:
                goalie_source_msg = sf.read().strip()

        mkt_path = os.path.join(config.DATA_DIR, "market_source.txt")
        mkt_msg = "🟡 No Market Lines"
        if os.path.exists(mkt_path):
            with open(mkt_path, "r", encoding="utf-8") as mf:
                mkt_msg = mf.read().strip()

        action_btns = _build_action_buttons()
        hud_lines = _build_hud_summary_lines()
        tier_drawer = _build_tier_table_drawer()
        latest_drawer = _build_latest_slate_drawer()
        arch_drawer = _build_architecture_drawer()
        tomorrow_lines = _build_tomorrow_lookahead(df_all, tomorrow)

        header_lines = [
            f"# 🏒 NHL Totals Signals: {today}",
            f"*Updated: {now_ct} | {goalie_source_msg} | {mkt_msg}*",
            "",
        ]
        if action_btns:
            header_lines += [action_btns, ""]

        if df.empty:
            report_lines = header_lines + hud_lines + [f"*No games scheduled for {today}.*", ""] + latest_drawer + tier_drawer + tomorrow_lines + arch_drawer
            report = "\n".join(report_lines)
        else:
            def is_fully_confirmed(r):
                a_stat = str(r["away_goalie"]).upper()
                h_stat = str(r["home_goalie"]).upper()
                return ("CONFIRMED" in a_stat or "PROJECTED" in a_stat) and (
                    "CONFIRMED" in h_stat or "PROJECTED" in h_stat
                )

            def b2b_note(r):
                tags = []
                if str(r["away"]) in b2b_teams:
                    tags.append(f"{r['away']} B2B")
                if str(r["home"]) in b2b_teams:
                    tags.append(f"{r['home']} B2B")
                return f" *(🔋 {', '.join(tags)})*" if tags else ""

            df["both_confirmed"] = df.apply(is_fully_confirmed, axis=1)
            df["active_o55"] = df.get("over_55_goalie_pct", df["over_55_pct"])
            df["active_u65"] = df.get("under_65_goalie_pct", df["under_65_pct"])
            df["active_fair"] = df.get("fair_total_goalie", df["fair_total"])
            df["book_num"] = pd.to_numeric(df.get("book_line"), errors="coerce")
            df["edge_num"] = pd.to_numeric(df.get("market_edge"), errors="coerce")
            df["b_over_num"] = pd.to_numeric(df.get("book_over_pct"), errors="coerce")
            df["b_under_num"] = pd.to_numeric(df.get("book_under_pct"), errors="coerce")
            df["b2b_tag"] = df.apply(b2b_note, axis=1)

            has_book_lines = df["book_num"].notna().any()

            report_sections = list(header_lines) + list(hud_lines)

            # --- 1. BOOK-AWARE GOALIE TRAP & SHIFT ALERTS ---
            report_sections.append("## 🚨 GOALIE TRAP & IMPACT ALERTS")
            trap_alerts = []
            for _, r in df.iterrows():
                if not r["both_confirmed"]:
                    continue
                net_delta = float(r.get("net_goalie_delta", 0.0))
                xg_fair = float(r["fair_total"])
                g_fair = float(r["active_fair"])
                bk = r["book_num"]

                if pd.notna(bk):
                    b_over = float(r["b_over_num"])
                    b_under = float(r["b_under_num"])
                    if xg_fair > bk and net_delta >= 0.16:
                        txt = (
                            f"- 🛑 **CONFIRMED OVER TRAP vs Book {bk}: {r['away']} @ {r['home']}** ({r['puck_drop_ct']}){r['b2b_tag']}\n"
                            f"  - *Base xG ({xg_fair}) leaned Over {bk}*, but goalies provide **-{abs(net_delta):.2f} suppression** $\\rightarrow$ "
                            f"Active Total **{g_fair}** *(Over {bk} adjusts to {round(b_over*100, 1)}%)*."
                        )
                        trap_alerts.append(txt)
                    elif xg_fair < bk and net_delta <= -0.16:
                        txt = (
                            f"- 🛑 **CONFIRMED UNDER VULNERABILITY vs Book {bk}: {r['away']} @ {r['home']}** ({r['puck_drop_ct']}){r['b2b_tag']}\n"
                            f"  - *Base xG ({xg_fair}) leaned Under {bk}*, but backups add **+{abs(net_delta):.2f} extra goals** $\\rightarrow$ "
                            f"Active Total **{g_fair}** *(Under {bk} adjusts to {round(b_under*100, 1)}%)*."
                        )
                        trap_alerts.append(txt)
                    elif b_over > 0.55 and net_delta <= -0.12:
                        txt = (
                            f"- 🔥 **CONFIRMED GREEN LIGHT OVER {bk}: {r['away']} @ {r['home']}** ({r['puck_drop_ct']}){r['b2b_tag']}\n"
                            f"  - Model clears Book {bk} (**{g_fair}** vs **{bk}**) boosted by backups (**+{abs(net_delta):.2f} goals**) | "
                            f"Prob: **{round(b_over*100, 1)}%**."
                        )
                        trap_alerts.append(txt)
                else:
                    if r["over_55_pct"] > 0.55 and net_delta >= 0.16:
                        txt = (
                            f"- 🛑 **CONFIRMED OVER TRAP: {r['away']} @ {r['home']}** ({r['puck_drop_ct']}){r['b2b_tag']}\n"
                            f"  - *Base xG liked Over 5.5 ({round(r['over_55_pct']*100, 1)}%)*, but goalies provide **-{abs(net_delta):.2f} suppression** $\\rightarrow$ "
                            f"**{g_fair}** *(Over 5.5: {round(r['active_o55']*100, 1)}%)*."
                        )
                        trap_alerts.append(txt)
                    elif r["under_65_pct"] > 0.55 and net_delta <= -0.16:
                        txt = (
                            f"- 🛑 **CONFIRMED UNDER VULNERABILITY: {r['away']} @ {r['home']}** ({r['puck_drop_ct']}){r['b2b_tag']}\n"
                            f"  - *Base xG liked Under 6.5 ({round(r['under_65_pct']*100, 1)}%)*, but backups add **+{abs(net_delta):.2f} goals** $\\rightarrow$ "
                            f"**{g_fair}** *(Under 6.5: {round(r['active_u65']*100, 1)}%)*."
                        )
                        trap_alerts.append(txt)
                    elif r["over_55_pct"] > 0.55 and net_delta <= -0.12:
                        txt = (
                            f"- 🔥 **CONFIRMED GREEN LIGHT OVER: {r['away']} @ {r['home']}** ({r['puck_drop_ct']}){r['b2b_tag']}\n"
                            f"  - High chance-creation boosted by backups (**+{abs(net_delta):.2f} goals**) | Total: **{g_fair}** | "
                            f"Over 5.5: **{round(r['active_o55']*100, 1)}%**."
                        )
                        trap_alerts.append(txt)

            if trap_alerts:
                report_sections.extend(trap_alerts + [""])
            else:
                report_sections.append("*No extreme goalie traps detected among confirmed starters.*\n")

            # --- 2. VERIFIED EDGES VS. POSTED BOOK LINE ---
            conf_df = df[df["both_confirmed"]].copy()
            unconf_df = df[~df["both_confirmed"]].copy()
            if has_book_lines:
                report_sections.append("## 💎 VERIFIED EDGES VS. POSTED BOOK LINE (>55% Win Prob)")
                book_conf = conf_df[conf_df["book_num"].notna()].copy()
                b_overs = book_conf[book_conf["b_over_num"] > 0.55].sort_values("b_over_num", ascending=False)
                b_unders = book_conf[book_conf["b_under_num"] > 0.55].sort_values("b_under_num", ascending=False)
                priced_in = book_conf[(book_conf["b_over_num"] <= 0.55) & (book_conf["b_under_num"] <= 0.55)]

                if b_overs.empty and b_unders.empty:
                    report_sections.append("*No verified >55% edges against posted book lines yet. Check back closer to puck drop.*\n")
                else:
                    if not b_overs.empty:
                        report_sections.append("### 📈 Over vs. Book Line")
                        for _, r in b_overs.iterrows():
                            prob = float(r["b_over_num"])
                            bk = r["book_num"]
                            ed = float(r["edge_num"])
                            sc = f" *(Proj: {r['expected_score']})*" if pd.notna(r.get("expected_score")) else ""
                            report_sections.append(f"- {_tier_badge(prob)} **OVER {bk}:** **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Model: **{r['active_fair']}** vs Book: **{bk}** (*{ed:+.2f}*) | Prob: **{round(prob*100, 1)}%**{sc}{r['b2b_tag']}")
                    if not b_unders.empty:
                        report_sections.append("### 📉 Under vs. Book Line")
                        for _, r in b_unders.iterrows():
                            prob = float(r["b_under_num"])
                            bk = r["book_num"]
                            ed = float(r["edge_num"])
                            sc = f" *(Proj: {r['expected_score']})*" if pd.notna(r.get("expected_score")) else ""
                            report_sections.append(f"- {_tier_badge(prob)} **UNDER {bk}:** **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Model: **{r['active_fair']}** vs Book: **{bk}** (*{ed:+.2f}*) | Prob: **{round(prob*100, 1)}%**{sc}{r['b2b_tag']}")
                    report_sections.append("")

                if not priced_in.empty:
                    pi_list = [f"{r['away']} @ {r['home']} ({r['active_fair']} vs {r['book_num']})" for _, r in priced_in.iterrows()]
                    report_sections.append(f"*Market Already Priced In (No Edge): {', '.join(pi_list)}*\n")

                # --- 2B. ALT 5.5 / 6.5 WATCHLIST (60%+ CONVICTION ONLY) ---
                alt_conf = []
                for _, r in book_conf.iterrows():
                    bk = float(r["book_num"])
                    o55 = float(r["active_o55"])
                    u65 = float(r["active_u65"])
                    if bk > 5.5 and o55 >= 0.60:
                        be = _breakeven_american(o55)
                        alt_conf.append((o55, f"- 🔥🔥 **ALT OVER 5.5:** **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Total: **{r['active_fair']}** (Book: {bk}) | Prob: **{round(o55*100, 1)}%** *(Need better than {be})*{r['b2b_tag']}"))
                    if bk < 6.5 and u65 >= 0.60:
                        be = _breakeven_american(u65)
                        alt_conf.append((u65, f"- 🔥🔥 **ALT UNDER 6.5:** **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Total: **{r['active_fair']}** (Book: {bk}) | Prob: **{round(u65*100, 1)}%** *(Need better than {be})*{r['b2b_tag']}"))

                alt_pend = []
                for _, r in unconf_df[unconf_df["book_num"].notna()].iterrows():
                    bk = float(r["book_num"])
                    o55 = float(r["over_55_pct"])
                    u65 = float(r["under_65_pct"])
                    if bk > 5.5 and o55 >= 0.60:
                        be = _breakeven_american(o55)
                        alt_pend.append((o55, f"- ⏳ *Pending Alt O5.5:* **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Base: **{r['fair_total']}** (Book: {bk}) | Prob: **{round(o55*100, 1)}%** *(Need better than {be})*{r['b2b_tag']}"))
                    if bk < 6.5 and u65 >= 0.60:
                        be = _breakeven_american(u65)
                        alt_pend.append((u65, f"- ⏳ *Pending Alt U6.5:* **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Base: **{r['fair_total']}** (Book: {bk}) | Prob: **{round(u65*100, 1)}%** *(Need better than {be})*{r['b2b_tag']}"))

                alt_conf.sort(key=lambda x: x[0], reverse=True)
                alt_pend.sort(key=lambda x: x[0], reverse=True)
                if alt_conf or alt_pend:
                    report_sections.append("### 🎯 Alt Line Watchlist (60%+ Only — Shop Odds)")
                    for _, txt in alt_conf:
                        report_sections.append(txt)
                    for _, txt in alt_pend:
                        report_sections.append(txt)
                    report_sections.append("")
            else:
                report_sections.append("## 🔒 VERIFIED SIGNALS (Clear Directional Lean Only)")
                c_o55 = conf_df[(conf_df["active_o55"] > 0.55) & (conf_df["active_u65"] <= 0.55)].sort_values("active_o55", ascending=False)
                c_u65 = conf_df[(conf_df["active_u65"] > 0.55) & (conf_df["active_o55"] <= 0.55)].sort_values("active_u65", ascending=False)
                if c_o55.empty and c_u65.empty:
                    report_sections.append("*No clear verified directional signals yet. Check back closer to puck drop.*\n")
                else:
                    if not c_o55.empty:
                        report_sections.append("### 📈 Verified Over 5.5")
                        for _, r in c_o55.iterrows():
                            prob = float(r["active_o55"])
                            sc = f" *(Proj: {r['expected_score']})*" if pd.notna(r.get("expected_score")) else ""
                            report_sections.append(f"- {_tier_badge(prob)} **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Total: **{r['active_fair']}** | Over 5.5: **{round(prob*100, 1)}%**{sc}{r['b2b_tag']}")
                    if not c_u65.empty:
                        report_sections.append("### 📉 Verified Under 6.5")
                        for _, r in c_u65.iterrows():
                            prob = float(r["active_u65"])
                            sc = f" *(Proj: {r['expected_score']})*" if pd.notna(r.get("expected_score")) else ""
                            report_sections.append(f"- {_tier_badge(prob)} **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Total: **{r['active_fair']}** | Under 6.5: **{round(prob*100, 1)}%**{sc}{r['b2b_tag']}")
                    report_sections.append("")

            # --- 3. MOBILE GOALIE & BOOK LINE BREAKDOWN TABLE ---
            report_sections.append("## 🥅 GOALIE & BOOK LINE BREAKDOWN")
            if has_book_lines:
                report_sections.append("| Time | Matchup | Away Goalie | Home Goalie | Model | Book | Edge | Status |")
                report_sections.append("|:---|:---|:---|:---|:---:|:---:|:---:|:---:|")
            else:
                report_sections.append("| Time | Matchup | Away Goalie | Home Goalie | Impact | Total | Score | Status |")
                report_sections.append("|:---|:---|:---|:---|:---:|:---:|:---:|:---:|")

            for _, r in df.iterrows():
                a_gsax = float(r.get("away_gsax", 0.0))
                h_gsax = float(r.get("home_gsax", 0.0))
                net_delta = float(r.get("net_goalie_delta", 0.0))
                xg_fair = r["fair_total"]
                g_fair = r["active_fair"]

                a_str = _format_goalie_cell(r["away_goalie"], a_gsax)
                h_str = _format_goalie_cell(r["home_goalie"], h_gsax)
                status_icon = "🔒" if r["both_confirmed"] else "⏳"
                match_label = f"**{r['away']} @ {r['home']}**" + (" 🔋" if r["b2b_tag"] else "")

                if has_book_lines:
                    bk = r["book_num"]
                    ed = r["edge_num"]
                    bk_str = f"{bk}" if pd.notna(bk) else "-"
                    if pd.notna(ed):
                        ed_icon = "🔥 " if abs(ed) >= 0.40 else ""
                        ed_str = f"{ed_icon}{ed:+.2f}"
                    else:
                        ed_str = "-"
                    model_str = f"{xg_fair} $\\rightarrow$ **{g_fair}**" if r["both_confirmed"] and abs(g_fair - xg_fair) >= 0.05 else f"**{g_fair}**"
                    report_sections.append(f"| {r['puck_drop_ct']} | {match_label} | {a_str} | {h_str} | {model_str} | {bk_str} | {ed_str} | {status_icon} |")
                else:
                    sc_compact = _compact_score(r.get("expected_score", ""))
                    if not r["both_confirmed"]:
                        delta_str = "⏳ 0.00"
                    elif net_delta >= 0.12:
                        delta_str = f"🧊 {-net_delta:+.2f}"
                    elif net_delta <= -0.10:
                        delta_str = f"🔥 {-net_delta:+.2f}"
                    elif net_delta != 0:
                        delta_str = f"{-net_delta:+.2f}"
                    else:
                        delta_str = "➖ 0.00"
                    report_sections.append(f"| {r['puck_drop_ct']} | {match_label} | {a_str} | {h_str} | {delta_str} | {xg_fair} $\\rightarrow$ **{g_fair}** | {sc_compact} | {status_icon} |")
            report_sections.append("")

            # --- 4. PRELIMINARY BOOK EDGES ---
            prelim_lines = []
            if has_book_lines:
                unconf_b = unconf_df[unconf_df["book_num"].notna()].copy()
                for _, r in unconf_b.iterrows():
                    bo = float(r["b_over_num"])
                    bu = float(r["b_under_num"])
                    bk = r["book_num"]
                    ed = float(r["edge_num"])
                    if bo > 0.55:
                        txt = (
                            f"- {_tier_badge(bo)} *Over {bk}:* **{r['away']} @ {r['home']}** "
                            f"({r['puck_drop_ct']}) | Base: {r['fair_total']} vs Book {bk} "
                            f"(**{round(bo*100, 1)}%**, *{ed:+.2f}*) | "
                            f"{_format_goalie_cell(r['away_goalie'], float(r.get('away_gsax', 0)))} vs "
                            f"{_format_goalie_cell(r['home_goalie'], float(r.get('home_gsax', 0)))}{r['b2b_tag']}"
                        )
                        prelim_lines.append((bo, txt))
                    elif bu > 0.55:
                        txt = (
                            f"- {_tier_badge(bu)} *Under {bk}:* **{r['away']} @ {r['home']}** "
                            f"({r['puck_drop_ct']}) | Base: {r['fair_total']} vs Book {bk} "
                            f"(**{round(bu*100, 1)}%**, *{ed:+.2f}*) | "
                            f"{_format_goalie_cell(r['away_goalie'], float(r.get('away_gsax', 0)))} vs "
                            f"{_format_goalie_cell(r['home_goalie'], float(r.get('home_gsax', 0)))}{r['b2b_tag']}"
                        )
                        prelim_lines.append((bu, txt))
                prelim_lines.sort(key=lambda x: x[0], reverse=True)
                if prelim_lines:
                    report_sections.append("## ⏳ PRELIMINARY BOOK EDGES (Pending Goalies)")
                    for _, txt in prelim_lines:
                        report_sections.append(txt)
                    report_sections.append("")
            else:
                p_o55 = unconf_df[(unconf_df["over_55_pct"] > 0.55) & (unconf_df["under_65_pct"] <= 0.55)].sort_values("over_55_pct", ascending=False)
                p_u65 = unconf_df[(unconf_df["under_65_pct"] > 0.55) & (unconf_df["over_55_pct"] <= 0.55)].sort_values("under_65_pct", ascending=False)
                if not p_o55.empty or not p_u65.empty:
                    report_sections.append("## ⏳ PRELIMINARY SIGNALS (Clear Lean, Pending Goalies)")
                    for _, r in p_o55.iterrows():
                        prob = float(r["over_55_pct"])
                        sc = f" | Proj: {r['expected_score']}" if pd.notna(r.get("expected_score")) else ""
                        report_sections.append(f"- {_tier_badge(prob)} *Over 5.5:* **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Base: {r['fair_total']} (**{round(prob*100, 1)}%**){sc} | {_format_goalie_cell(r['away_goalie'], float(r.get('away_gsax', 0)))} vs {_format_goalie_cell(r['home_goalie'], float(r.get('home_gsax', 0)))}{r['b2b_tag']}")
                    for _, r in p_u65.iterrows():
                        prob = float(r["under_65_pct"])
                        sc = f" | Proj: {r['expected_score']}" if pd.notna(r.get("expected_score")) else ""
                        report_sections.append(f"- {_tier_badge(prob)} *Under 6.5:* **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Base: {r['fair_total']} (**{round(prob*100, 1)}%**){sc} | {_format_goalie_cell(r['away_goalie'], float(r.get('away_gsax', 0)))} vs {_format_goalie_cell(r['home_goalie'], float(r.get('home_gsax', 0)))}{r['b2b_tag']}")

            # Assemble drawers
            report_sections.extend(latest_drawer)
            report_sections.extend(tier_drawer)
            
            # --- BUILD ALT WATCHLIST DRAWER PROPERLY ---
            alt_conf = []
            if has_book_lines:
                for _, r in book_conf.iterrows():
                    bk = float(r["book_num"])
                    o55 = float(r["active_o55"])
                    u65 = float(r["active_u65"])
                    if bk > 5.5 and o55 >= 0.60:
                        be = _breakeven_american(o55)
                        alt_conf.append((o55, f"- 🔥🔥 **ALT OVER 5.5:** **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Total: **{r['active_fair']}** (Book: {bk}) | Prob: **{round(o55*100, 1)}%** *(Need better than {be})*{r['b2b_tag']}"))
                    if bk < 6.5 and u65 >= 0.60:
                        be = _breakeven_american(u65)
                        alt_conf.append((u65, f"- 🔥🔥 **ALT UNDER 6.5:** **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Total: **{r['active_fair']}** (Book: {bk}) | Prob: **{round(u65*100, 1)}%** *(Need better than {be})*{r['b2b_tag']}"))
                alt_conf.sort(key=lambda x: x[0], reverse=True)
                if alt_conf:
                    report_sections += [
                        "<details>",
                        f"<summary>🎯 Alt Line Watchlist (60%+ Only — {len(alt_conf)} Games) — Tap to expand</summary>",
                        ""
                    ] + [txt for _, txt in alt_conf] + ["", "</details>", ""]

            report_sections.extend(tomorrow_lines)
            report_sections.extend(arch_drawer)

            report_sections.append("---\n*Legend: 🔥🔥 60.0%+ | ⚡ 57.5–59.9% | ✅ 55.0–57.4% | 🟢 Confirmed | 🟡 Projected | ⚪ Unknown | 🔋 Back-to-Back*\n")

            report = "\n".join(report_sections)

        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        out_path = os.path.join(config.REPORTS_DIR, "daily_signals.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(report)

        with open("README.md", "w", encoding="utf-8") as f:
            f.write(report)

        return {"status": "GREEN", "error": ""}

    except Exception as e:
        return {"status": "RED", "error": str(e)}


if __name__ == "__main__":
    print(generate_signals_report())
