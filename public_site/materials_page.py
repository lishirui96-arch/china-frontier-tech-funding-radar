from __future__ import annotations


def render_materials_page(days: int = 30) -> str:
    period_buttons = "".join(
        f'<a class="materials-period {"active" if value == days else ""}" href="/materials?window={value}">近{value}天</a>'
        for value in (30, 90)
    )
    return f'''
    <div class="materials-page">
      <section class="materials-heading">
        <div class="materials-heading-copy"><span class="materials-heading-icon"><i data-lucide="layers-3"></i></span>
          <div><h1>材料融资热点雷达</h1><p>聚焦材料产业投融资动态，洞察细分赛道热点与资本趋势。</p></div>
        </div>
        <nav class="materials-periods" aria-label="材料融资统计周期">{period_buttons}</nav>
      </section>
      <section class="materials-metrics" aria-label="材料融资核心指标">
        <article><i data-lucide="circle-dollar-sign"></i><div><span>已披露融资金额</span><strong class="materials-pending">暂无可统计金额</strong></div></article>
        <article><i data-lucide="layers-3"></i><div><span>候选融资事件数</span><strong>0 起</strong></div></article>
        <article><i data-lucide="building-2"></i><div><span>涉及材料企业数</span><strong>0 家</strong></div><i class="materials-corner" data-lucide="arrow-up-right"></i></article>
        <article><i data-lucide="network"></i><div><span>覆盖材料细分领域数</span><strong>0 个</strong></div></article>
      </section>
      <p class="materials-notice">本页面聚焦材料领域的投融资事件，展示各材料细分领域的融资热点与数据概览（近{days}天）。</p>
      <section class="materials-main-grid">
        <article class="materials-panel material-distribution">
          <h2>各材料细分领域融资事件次数与占比 <small>0 条候选观察样本（近{days}天）</small></h2>
          <div class="materials-empty"><i data-lucide="bar-chart-3"></i><h3>暂无材料融资分布数据</h3><p>接入并审核材料融资数据后，将在这里展示各细分领域的事件次数与占比。</p></div>
        </article>
        <article class="materials-panel material-amount">
          <h2>已披露融资金额 <small>（正式Release辅助指标）</small></h2>
          <div class="material-amount-total"><i data-lucide="layers-3"></i><strong>暂无可统计金额</strong></div>
          <p class="material-amount-note"><i data-lucide="info"></i><span>仅统计可核验的披露金额。<small>未披露金额、金额区间、累计金额不计入</small></span></p>
          <h3>本周材料融资数据概览</h3>
          <dl class="material-amount-list">
            <div><dt>精确披露金额事件</dt><dd>0 起</dd></div>
            <div><dt>区间披露金额事件</dt><dd>0 起</dd></div>
            <div><dt>未披露金额事件</dt><dd>0 起</dd></div>
            <div><dt>美元融资事件</dt><dd>0 起</dd></div>
          </dl>
        </article>
      </section>
      <section class="materials-bottom-grid">
        <article class="materials-panel material-hot">
          <h2><i data-lucide="flame"></i>近期热点材料赛道 <small>（近{days}天，按融资热度）</small></h2>
          <div class="materials-empty materials-empty-compact"><i data-lucide="flame"></i><h3>暂无热点材料赛道</h3><p>产生有效材料融资样本后，将按融资热度生成排名。</p></div>
        </article>
        <article class="materials-panel material-latest">
          <div class="materials-panel-title"><h2><i data-lucide="file-text"></i>最新融资动态</h2></div>
          <div id="material-latest" class="materials-empty materials-empty-compact"><i data-lucide="file-x-2"></i><h3>暂无融资动态</h3><p>材料融资事件接入后将在这里按时间倒序展示。</p></div>
        </article>
      </section>
    </div>'''
