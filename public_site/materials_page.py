from __future__ import annotations

import html


MATERIAL_FIELDS = (
    ("新能源材料", 28, "17.9%"),
    ("半导体材料", 24, "15.4%"),
    ("生物医用材料", 20, "12.8%"),
    ("先进金属材料", 16, "10.3%"),
    ("高分子与复合材料", 14, "9.0%"),
    ("电子化学品", 12, "7.7%"),
    ("纳米材料", 10, "6.4%"),
    ("稀土与功能材料", 9, "5.8%"),
    ("催化与环保材料", 8, "5.1%"),
    ("光学材料", 6, "3.8%"),
    ("3D打印材料", 5, "3.2%"),
    ("储能材料", 4, "2.6%"),
)

HOT_TRACKS = (
    ("新能源材料", "储能、固态电池、钙钛矿等"),
    ("半导体材料", "先进制程、封装材料、电子特气"),
    ("生物医用材料", "医用高分子、植入材料、组织工程"),
    ("先进金属材料", "高温合金、轻量化材料等"),
    ("高分子与复合材料", "高性能树脂、碳纤维复合材料等"),
)

LATEST_EVENTS = (
    ("某固态电解质材料企业", "B轮融资", "5.2亿元", "2小时前"),
    ("某半导体材料厂商", "C轮融资", "3.0亿元", "5小时前"),
    ("某生物医用材料公司", "B+轮融资", "2.1亿元", "8小时前"),
    ("某先进金属材料企业", "A轮融资", "1.2亿元", "1天前"),
)


def esc(value: object) -> str:
    return html.escape(str(value))


def render_materials_page() -> str:
    bars = "".join(
        f'''<div class="material-bar-row"><span>{esc(name)}</span><i><u style="width:{count / 28 * 100:.1f}%"></u></i><b>{count} 起</b><em>{share}</em></div>'''
        for name, count, share in MATERIAL_FIELDS
    )
    hot_cards = "".join(
        f'''<article class="material-hot-card"><span>{index}</span><h3>{esc(name)}</h3><p>{esc(detail)}</p></article>'''
        for index, (name, detail) in enumerate(HOT_TRACKS, 1)
    )
    event_rows = "".join(
        f'''<li><i></i><div><b>{esc(company)}</b><span>{esc(round_name)}，金额 {esc(amount)}</span></div><time>{esc(time)}</time></li>'''
        for company, round_name, amount, time in LATEST_EVENTS
    )
    return f'''
    <div class="materials-page">
      <section class="materials-heading">
        <span class="materials-heading-icon"><i data-lucide="layers-3"></i></span>
        <div><h1>材料融资热点雷达</h1><p>聚焦材料产业投融资动态，洞察细分赛道热点与资本趋势。</p></div>
      </section>

      <section class="materials-metrics" aria-label="材料融资核心指标">
        <article><i data-lucide="circle-dollar-sign"></i><div><span>已披露融资金额</span><strong class="materials-pending">暂无可统计金额</strong></div></article>
        <article><i data-lucide="layers-3"></i><div><span>候选融资事件数</span><strong>156 起</strong></div></article>
        <article><i data-lucide="building-2"></i><div><span>涉及材料企业数</span><strong>143 家</strong></div><i class="materials-corner" data-lucide="arrow-up-right"></i></article>
        <article><i data-lucide="network"></i><div><span>覆盖材料细分领域数</span><strong>12 个</strong></div></article>
      </section>

      <p class="materials-notice">本页面聚焦材料领域的投融资事件，展示各材料细分领域的融资热点与数据概览（近30天）。</p>

      <section class="materials-main-grid">
        <article class="materials-panel material-distribution">
          <h2>各材料细分领域融资事件次数与占比 <small>156 条候选观察样本（近30天）</small></h2>
          <div class="material-bar-list">{bars}</div>
        </article>
        <article class="materials-panel material-amount">
          <h2>已披露融资金额 <small>（正式Release辅助指标）</small></h2>
          <div class="material-amount-total"><i data-lucide="layers-3"></i><strong>暂无可统计金额</strong></div>
          <p class="material-amount-note"><i data-lucide="info"></i><span>仅统计可核验的披露金额。<small>未披露金额、金额区间、累计金额不计入</small></span></p>
          <h3>本周材料融资数据概览</h3>
          <dl class="material-amount-list">
            <div><dt>精确披露金额事件</dt><dd>52 起</dd></div>
            <div><dt>区间披露金额事件</dt><dd>19 起（不计入金额）</dd></div>
            <div><dt>未披露金额事件</dt><dd>85 起</dd></div>
            <div><dt>美元融资事件</dt><dd>7 起（单独统计）</dd></div>
          </dl>
        </article>
      </section>

      <section class="materials-bottom-grid">
        <article class="materials-panel material-hot">
          <h2><i data-lucide="flame"></i>近期热点材料赛道 <small>（近30天，按融资热度）</small></h2>
          <div class="material-hot-grid">{hot_cards}</div>
        </article>
        <article class="materials-panel material-latest">
          <div class="materials-panel-title"><h2><i data-lucide="file-text"></i>最新融资动态</h2><a href="#material-latest">查看更多 <i data-lucide="chevron-right"></i></a></div>
          <ul id="material-latest">{event_rows}</ul>
        </article>
      </section>
    </div>'''
