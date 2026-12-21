from __future__ import annotations

import html
from math import ceil
from urllib.parse import urlencode


PAGE_SIZE = 25


def esc(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def materials_url(days: int, dimension: str, page: int = 1) -> str:
    params: dict[str, object] = {"window": days, "dimension": dimension}
    if page > 1:
        params["page"] = page
    return f"/materials?{urlencode(params)}".replace("&", "&amp;")


def category_url(category_id: str, days: int, dimension: str, anchor: str = "") -> str:
    url = f"/materials/categories/{esc(category_id)}?{urlencode({'window': days, 'dimension': dimension})}".replace("&", "&amp;")
    return f"{url}#{anchor}" if anchor else url


def filter_controls(days: int, dimension: str) -> str:
    periods = "".join(
        f'<a class="materials-period {"active" if value == days else ""}" '
        f'href="{materials_url(value, dimension)}">近{value}天</a>'
        for value in (30, 90, 365)
    )
    dimensions = "".join(
        f'<a class="materials-dimension {"active" if value == dimension else ""}" '
        f'href="{materials_url(days, value)}">{label}</a>'
        for value, label in (("material", "按材料"), ("application", "按应用"))
    )
    return f'''<div class="materials-filters">
      <nav class="materials-periods" aria-label="材料融资统计周期">{periods}</nav>
      <div class="materials-dimension-filter"><span>分类方式</span><nav aria-label="材料融资分类方式">{dimensions}</nav></div>
    </div>'''


def heading(days: int, dimension: str) -> str:
    return f'''
      <section class="materials-heading">
        <div class="materials-heading-copy"><span class="materials-heading-icon"><i data-lucide="layers-3"></i></span>
          <div><h1>材料融资热点雷达</h1><p>聚焦材料产业投融资动态，洞察细分赛道热点与资本趋势。</p></div>
        </div>
        {filter_controls(days, dimension)}
      </section>'''


def category_cards(data: dict) -> str:
    days = data["window"]
    dimension = data["dimension"]
    cards = []
    for category in sorted(data["primary_category_statistics"], key=lambda row: row["display_order"]):
        number = f'{category["display_order"]:02d}'
        other_class = " material-category-other" if category["category_id"].endswith("-OTHER") else ""
        cards.append(
            f'<a class="material-category-card{other_class}" href="{category_url(category["category_id"], days, dimension)}">'
            f'<span>{number}</span><h3>{esc(category["category_name"])}</h3></a>'
        )
    return "".join(cards)


def distribution_rows(data: dict) -> str:
    days = data["window"]
    dimension = data["dimension"]
    rows = data["primary_category_statistics"]
    formal = sorted(
        (row for row in rows if not row["category_id"].endswith("-OTHER")),
        key=lambda row: (-row["event_count"], row["display_order"]),
    )
    other = [row for row in rows if row["category_id"].endswith("-OTHER")]
    maximum = max((row["event_count"] for row in rows), default=0) or 1
    rendered = []
    for row in formal + other:
        width = row["event_count"] / maximum * 100
        other_class = " material-bar-other" if row["category_id"].endswith("-OTHER") else ""
        rendered.append(
            f'<a class="material-bar-row{other_class}" href="{category_url(row["category_id"], days, dimension)}" '
            f'data-category-id="{esc(row["category_id"])}"><span>{esc(row["category_name"])}</span>'
            f'<i><u style="width:{width:.1f}%"></u></i><b>{row["event_count"]} 起</b><em>{row["share"]:.1%}</em></a>'
        )
    return "".join(rendered)


def event_status(event: dict) -> str:
    if event.get("other_group"):
        return str(event["other_group"])
    if event.get("verification_status") == "provisional_classification":
        return "合理推断，待进一步验证"
    if event.get("primary_pending_confirmation") == "yes":
        return "主分类待确认"
    return "已分类"


def event_row(event: dict, compact: bool = False) -> str:
    path = event.get("category_path") or ("其他 > " + event_status(event))
    source = event.get("source_url") or "#"
    summary = event.get("summary") or "融资摘要待补充"
    main_material = event.get("main_material") or ""
    material = (
        main_material
        if main_material and main_material not in {"待分类", "待审核", "待核验"}
        else event.get("core_product") or event.get("intro") or "主营材料待补充"
    )
    business = event.get("intro") or "主营业务待补充"
    reason = event.get("review_reason") or "—"
    role = event.get("business_role_label") or ""
    basis = event.get("classification_basis_label") or ""
    confidence = event.get("classification_confidence") or ""
    inference = event.get("inference_reason") or ""
    evidence_url = event.get("classification_evidence_url") or ""
    role_tag = f'<span class="material-status-tag">{esc(role)}</span>' if role else ""
    multi_tag = '<span class="material-status-tag">多应用</span>' if event.get("application_mapping_count", 0) > 1 else ""
    evidence_link = (
        f'<a href="{esc(evidence_url)}" target="_blank" rel="noopener noreferrer">分类依据<i data-lucide="external-link"></i></a>'
        if evidence_url else ""
    )
    if compact:
        return f'''<li class="material-detail-event" data-event-id="{esc(event['stable_event_id'])}">
          <div><b>{esc(event['company'])}</b><span class="material-status-tag">{esc(event_status(event))}</span>{role_tag}{multi_tag}</div>
          <p>{esc(event.get('date'))} · {esc(event.get('round') or '未披露')} · {esc(material)}</p>
          <small>主营业务：{esc(business)}</small>
          <small>{esc(path)}</small><small>{esc(reason)}</small>{f'<small>分类依据：{esc(basis)}；置信度：{esc(confidence)}</small>' if basis else ''}{f'<small>推断说明：{esc(inference)}</small>' if inference else ''}
          <a href="/events/{esc(event['stable_event_id'])}">事件详情<i data-lucide="arrow-up-right"></i></a>
          <a href="{esc(source)}" target="_blank" rel="noopener noreferrer">原始来源<i data-lucide="external-link"></i></a>{evidence_link}
        </li>'''
    return f'''<article class="material-news-card" data-event-id="{esc(event['stable_event_id'])}">
      <div class="material-news-heading"><div><h3>{esc(event['company'])}</h3><span class="material-status-tag">{esc(event_status(event))}</span>{role_tag}{multi_tag}</div><time>{esc(event.get('date'))}</time></div>
      <p class="material-news-product"><b>主营业务：</b>{esc(business)}</p>
      <p class="material-news-product"><b>主营材料/核心产品：</b>{esc(material)}</p>
      {f'<p class="material-news-product"><b>业务类型：</b>{esc(role)}；分类依据：{esc(basis)}；置信度：{esc(confidence)}</p>' if role else ''}
      {f'<p class="material-news-product"><b>推断说明：</b>{esc(inference)}</p>' if inference else ''}
      <p>{esc(summary)}</p>
      <div class="material-news-meta"><span>{esc(event.get('round') or '未披露')}</span><span>{esc(path)}</span>
        <a href="/events/{esc(event['stable_event_id'])}">事件详情<i data-lucide="arrow-up-right"></i></a>
        <a href="{esc(source)}" target="_blank" rel="noopener noreferrer">原始来源<i data-lucide="external-link"></i></a>{evidence_link}</div>
    </article>'''


def pagination(days: int, dimension: str, current: int, pages: int) -> str:
    if pages <= 1:
        return ""
    visible = sorted({1, pages, current, max(1, current - 1), min(pages, current + 1)})
    links = []
    previous = 0
    for number in visible:
        if previous and number - previous > 1:
            links.append("<span>…</span>")
        links.append(
            f'<a class="{"active" if number == current else ""}" href="{materials_url(days, dimension, number)}">{number}</a>'
        )
        previous = number
    return f'<nav class="materials-pagination" aria-label="材料融资事件分页">{"".join(links)}</nav>'


def render_materials_page(data: dict, page: int = 1) -> str:
    days = data["window"]
    dimension = data["dimension"]
    dimension_label = "材料" if dimension == "material" else "应用"
    visible_events = [event for event in data["financing_events"] if event["other_group"] != "不纳入材料统计"]
    total_pages = max(1, ceil(len(visible_events) / PAGE_SIZE))
    page = min(max(1, page), total_pages)
    start = (page - 1) * PAGE_SIZE
    page_events = visible_events[start:start + PAGE_SIZE]
    classified_label = "网站有效应用分类事件" if dimension == "application" else "当前维度正式分类事件"
    classified_note = (
        f"{data.get('application_mapping_count', 0)}条映射 · {data.get('multi_application_event_count', 0)}起多应用"
        if dimension == "application" else "可靠primary主分类"
    )
    other_note = "其他（待进一步分类）" if dimension == "application" else "待分类及边界待核验"
    application_state_note = (
        f"Other共{data.get('other_event_count', 0)}起：用途未定{data.get('confirmed_material_application_unknown_count', 0)}起，"
        f"材料边界待核验{data.get('application_pending_boundary_count', 0)}起。"
        if dimension == "application" else ""
    )
    method_note = data.get("methodology", "")
    return f'''
    <div class="materials-page" data-window="{days}" data-dimension="{dimension}">
      {heading(days, dimension)}
      <section class="materials-metrics" aria-label="材料融资核心指标">
        <article><i data-lucide="layers-3"></i><div><span>材料融资及待核验候选事件</span><strong>{data['chart_denominator']} 起</strong><small>不含明确排除事件</small></div></article>
        <article><i data-lucide="building-2"></i><div><span>候选事件涉及企业</span><strong>{data['unique_company_count']} 家</strong><small>按company_id去重</small></div></article>
        {f'<article><i data-lucide="badge-check"></i><div><span>正式应用分类事件</span><strong>{data["confirmed_classified_event_count"]} 起</strong><small>S/A/B级，经核验分类</small></div></article>' if dimension == 'application' else f'<article><i data-lucide="network"></i><div><span>{classified_label}</span><strong>{data["classified_event_count"]} 起</strong><small>{classified_note}</small></div></article>'}
        {f'<article><i data-lucide="shield-alert"></i><div><span>其他分类</span><strong>{data["other_event_count"]} 起</strong><small>用途未定及材料边界待核验</small></div></article>' if dimension == 'application' else f'<article><i data-lucide="shield-alert"></i><div><span>其他类别事件</span><strong>{data["other_event_count"]} 起</strong><small>{other_note}</small></div></article>'}
      </section>
      <p class="materials-notice">近{days}天数据窗口：{esc(data['coverage_start'])}至{esc(data['coverage_end'])}；来源事件{data['source_event_count']}起，明确排除{data['out_of_scope_event_count']}起。{esc(application_state_note)}数据截止日：{esc(data['data_as_of'])}。</p>
      <section class="materials-main-grid">
        <article class="materials-panel material-distribution">
          <h2>各{dimension_label}类型融资事件次数与占比 <small>{data['chart_denominator']}起图表样本（近{days}天）</small></h2>
          <div class="material-bar-list">{distribution_rows(data)}</div>
          <p class="materials-method-note">正式类别按事件数从高到低排列，“其他”固定在末行。{esc(method_note)}柱长按当前最大事件数计算，右侧占比按图表分母计算。</p>
        </article>
        <article class="materials-panel material-hot material-hot-side material-category-navigation">
          <h2><i data-lucide="layers-3"></i>近期热点{dimension_label}赛道</h2>
          <div class="material-category-grid">{category_cards(data)}</div>
        </article>
      </section>
      <section class="materials-panel material-news-section">
        <div class="materials-panel-title"><div><h2><i data-lucide="file-text"></i>融资事件新闻</h2><p>按披露日期倒序 · 共{len(visible_events)}起 · 第{page}/{total_pages}页</p></div><span>当前标签：按{dimension_label}</span></div>
        <div class="material-news-list">{"".join(event_row(event) for event in page_events)}</div>
        {pagination(days, dimension, page, total_pages)}
      </section>
    </div>'''


def node_link(node: dict, days: int, dimension: str) -> str:
    pending = f'<small>{esc(node["detail_status"])}</small>' if node.get("detail_status") else ""
    return f'''<a class="material-taxonomy-node" href="{category_url(node['category_id'], days, dimension)}">
      <span><b>{esc(node['category_name'])}</b>{pending}</span><em>{node['event_count']}起 · {node['company_count']}家</em><i data-lucide="chevron-right"></i></a>'''


def detail_event_section(title: str, events: list[dict], note: str = "") -> str:
    body = "".join(event_row(event, compact=True) for event in events)
    if not body:
        body = '<p class="material-detail-empty">当前窗口暂无关联融资事件。</p>'
    note_html = f"<p>{esc(note)}</p>" if note else ""
    return f'<section class="materials-panel material-detail-events"><div class="materials-panel-title"><div><h2>{esc(title)}</h2>{note_html}</div><span>{len(events)}起</span></div><ul>{body}</ul></section>'


def render_material_category_page(detail: dict) -> str:
    node = detail["node"]
    days = detail["window"]
    dimension = detail["dimension"]
    dimension_label = "按材料" if dimension == "material" else "按应用"
    crumbs = [
        f'<a href="{materials_url(days, dimension)}">材料融资</a>',
        *[f'<a href="{category_url(item["category_id"], days, dimension)}">{esc(item["category_name"])}</a>' for item in detail["ancestors"]],
        f'<span>{esc(node["category_name"])}</span>',
    ]
    breadcrumb = '<i data-lucide="chevron-right"></i>'.join(crumbs)
    children = "".join(node_link(child, days, dimension) for child in node["children"])
    if not children:
        children = '<p class="material-detail-empty">该正式节点没有下一级分类。</p>'
    refinement = ""
    if detail["refinement_pending_events"]:
        label = "细分分类待核验" if node["category_level"] == 1 else "具体材料待核验"
        refinement = detail_event_section(label, detail["refinement_pending_events"], "已确认属于当前节点，但尚未可靠确认下一层分类。")
    secondary = detail_event_section(
        "辅助标签关联事件",
        detail["secondary_events"],
        "辅助标签不参与一级柱状图或主分类事件数，单独列示以避免重复统计。",
    ) if detail["secondary_events"] else ""
    pending_primary = detail_event_section(
        "主分类待确认的多应用事件",
        detail.get("primary_pending_events", []),
        "应用标签已有证据支持，但当前资料不足以可靠指定唯一主分类，保留primary_pending_confirmation。",
    ) if detail.get("primary_pending_events") else ""
    potential = detail_event_section(
        "潜在应用映射",
        detail.get("potential_events", []),
        "仅表示已核实产品与该技术应用存在可靠关联；企业实际用途、客户与商业化状态尚未验证，不计入正式或暂定分类统计。",
    ) if detail.get("potential_events") else ""
    return f'''
    <div class="materials-page material-category-page" data-window="{days}" data-dimension="{dimension}">
      <nav class="material-breadcrumb" aria-label="面包屑">{breadcrumb}</nav>
      <section class="material-category-hero"><span>{node['display_order']:02d}</span><div><small>{dimension_label} · {node['category_id']}</small><h1>{esc(node['category_name'])}</h1><p>{esc(node['category_path'])} · 当前窗口{node['event_count']}起、{node['company_count']}家</p></div></section>
      <section class="materials-panel material-category-browser">
        <div class="materials-panel-title"><h2>{'下级正式分类' if node['children'] else '正式分类节点'}</h2><a href="{materials_url(days, dimension)}"><i data-lucide="arrow-left"></i>返回材料融资首页</a></div>
        <div class="material-taxonomy-list">{children}</div>
      </section>
      {refinement}
      {detail_event_section('分类关联融资事件', detail['primary_events'], '展示计入当前分类统计的事件；材料维度包含主分类及明确的多标签分类。')}
      {pending_primary}
      {secondary}
      {potential}
    </div>'''


def render_other_category_page(data: dict, category_id: str) -> str:
    days = data["window"]
    dimension = data["dimension"]
    display_number = 7 if dimension == "material" else 15
    groups = data["other_groups"]
    if dimension == "application":
        events = groups["潜在应用"] + groups["已确认材料业务但用途未确定"] + groups["材料边界待核验"]
        reasons = sorted({event.get("unclassified_reason_code") or "历史遗留" for event in events})
        states = sorted({event.get("other_group") or "其他（待进一步分类）" for event in events})
        materials = sorted({event.get("main_material") or "材料待补充" for event in events})
        years = sorted({str(event.get("date", ""))[:4] for event in events if event.get("date")}, reverse=True)
        rows = []
        for event in events:
            reason_code = event.get("unclassified_reason_code") or "历史遗留"
            material = event.get("main_material") or "材料待补充"
            product = event.get("core_product") or event.get("intro") or "核心产品待补充"
            source = event.get("source_url") or "#"
            rows.append(f'''<li class="material-detail-event application-other-event"
              data-company="{esc(event.get('company'))}" data-product="{esc(product)}"
              data-date="{esc(event.get('date'))}" data-material="{esc(material)}" data-reason="{esc(reason_code)}" data-state="{esc(event.get('other_group'))}">
              <div><b>{esc(event.get('company'))}</b><span class="material-status-tag">{esc(event.get('other_group') or '其他（待进一步分类）')}</span></div>
              <p>{esc(event.get('date'))} · {esc(event.get('round') or '未披露')} · {esc(product)}</p>
              <small>材料：{esc(material)}；{esc(event.get('category_path') or event.get('material_category_path') or '材料分类信息见V5')}</small>
              <small>未分类原因：{esc(event.get('review_reason') or '历史遗留，待复核')}</small>
              <small>stable_event_id：{esc(event.get('stable_event_id'))}；company_id：{esc(event.get('company_id'))}</small>
              {f'<a href="/events/{esc(event.get("stable_event_id"))}">查看潜在应用依据<i data-lucide="arrow-up-right"></i></a>' if event.get('final_application_state') == 'potential_application_unverified' else ''}
              <a href="{esc(source)}" target="_blank" rel="noopener noreferrer">原始来源<i data-lucide="external-link"></i></a>
            </li>''')
        options = lambda values: "".join(f'<option value="{esc(value)}">{esc(value)}</option>' for value in values)
        return f'''
        <div class="materials-page material-category-page material-other-page" data-window="{days}" data-dimension="application">
          <nav class="material-breadcrumb"><a href="{materials_url(days, dimension)}">材料融资</a><i data-lucide="chevron-right"></i><span>其他（待进一步分类）</span></nav>
          <section class="material-category-hero material-other-hero"><span>{display_number:02d}</span><div><small>{esc(category_id)} · 网站展示分组，非分类节点</small><h1>其他（待进一步分类）</h1><p>当前窗口{len(events)}起。事件保留stable_event_id，后续取得有效映射后会自动迁移到对应应用分类。</p></div></section>
          <section class="materials-panel application-other-controls" aria-label="待分类事件筛选">
            <label>搜索企业或产品<input id="application-other-search" type="search" placeholder="输入企业名称或产品名称"></label>
            <label>融资年份<select id="application-other-year"><option value="">全部年份</option>{options(years)}</select></label>
            <label>材料类型<select id="application-other-material"><option value="">全部材料</option>{options(materials)}</select></label>
            <label>审核状态<select id="application-other-state"><option value="">全部状态</option>{options(states)}</select></label>
            <label>未分类原因<select id="application-other-reason"><option value="">全部原因</option>{options(reasons)}</select></label>
            <span id="application-other-result-count">显示 {len(events)} 起</span>
          </section>
          <section class="materials-panel material-detail-events"><ul id="application-other-list">{''.join(rows)}</ul></section>
          <script>(function(){{const list=[...document.querySelectorAll('.application-other-event')];const q=document.getElementById('application-other-search');const y=document.getElementById('application-other-year');const m=document.getElementById('application-other-material');const s=document.getElementById('application-other-state');const r=document.getElementById('application-other-reason');const count=document.getElementById('application-other-result-count');function apply(){{const term=q.value.trim().toLowerCase();let shown=0;list.forEach(function(item){{const ok=(!term||(item.dataset.company+' '+item.dataset.product).toLowerCase().includes(term))&&(!y.value||item.dataset.date.startsWith(y.value))&&(!m.value||item.dataset.material===m.value)&&(!s.value||item.dataset.state===s.value)&&(!r.value||item.dataset.reason===r.value);item.hidden=!ok;if(ok)shown++;}});count.textContent='显示 '+shown+' 起';}}[q,y,m,s,r].forEach(function(input){{input.addEventListener('input',apply);input.addEventListener('change',apply);}});}})();</script>
        </div>'''
    viewable = sum(len(events) for events in groups.values())
    group_html = []
    descriptions = {
        "待分类": "材料边界已纳入，但当前维度尚无可靠正式一级分类。",
        "材料边界待核验": "尚未确认是否具有独立材料主营产品。",
        "不纳入材料统计": "仅作为来源观察记录，不计入柱状图及材料主统计。",
    }
    for index, name in enumerate(("待分类", "材料边界待核验", "不纳入材料统计")):
        events = groups[name]
        group_html.append(f'''<details class="material-other-group" id="other-group-{index + 1}" {'open' if index == 0 else ''}>
          <summary><span><b>{esc(name)}</b><small>{esc(descriptions[name])}</small></span><em>{len(events)}起</em><i data-lucide="chevron-down"></i></summary>
          <ul>{''.join(event_row(event, compact=True) for event in events) or '<p class="material-detail-empty">当前窗口无记录。</p>'}</ul>
        </details>''')
    return f'''
    <div class="materials-page material-category-page material-other-page" data-window="{days}" data-dimension="{dimension}">
      <nav class="material-breadcrumb"><a href="{materials_url(days, dimension)}">材料融资</a><i data-lucide="chevron-right"></i><span>其他</span></nav>
      <section class="material-category-hero material-other-hero"><span>{display_number:02d}</span><div><small>{esc(category_id)} · 展示补充类别</small><h1>其他</h1><p>可查看事件总数{viewable}起；计入柱状图的其他事件数{data['other_event_count']}起；明确排除{data['out_of_scope_event_count']}起仅作观察。</p></div></section>
      <section class="materials-panel material-other-summary"><div><b>{len(groups['待分类'])}</b><span>待分类</span></div><div><b>{len(groups['材料边界待核验'])}</b><span>材料边界待核验</span></div><div><b>{len(groups['不纳入材料统计'])}</b><span>不纳入材料统计</span></div></section>
      <section class="material-other-groups">{''.join(group_html)}</section>
    </div>'''
