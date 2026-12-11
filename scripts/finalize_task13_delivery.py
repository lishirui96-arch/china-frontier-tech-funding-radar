from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / "classification_basis" / "application"
TASK12 = ROOT / "work" / "materials" / "application_classification" / "task_12"
OUT = ROOT / "work" / "materials" / "application_classification" / "task_13"
EVENTS = ROOT / "work" / "materials" / "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V5.csv"
COMPLETED_DATE = "2026-12-11"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return [dict(row) for row in csv.DictReader(stream)]


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def mapping(category_id: str, confidence: str, basis: str, clue: str, reason: str) -> dict[str, str]:
    return {
        "category_id": category_id,
        "classification_confidence": confidence,
        "classification_basis_type": basis,
        "downstream_clue": clue,
        "classification_reason": reason,
    }


CONFIRMED: dict[str, list[dict[str, str]]] = {
    "昭原科技": [mapping("APP-01", "B", "industry_chain_application", "平台明确服务半导体材料科学计算与研发。", "AI材料研发平台的明确服务对象包含半导体，按产业链相关应用归入半导体一级节点。")],
    "聚利珑新材料": [mapping("APP-10", "B", "industry_chain_application", "企业定位为新能源复合材料方案服务商。", "复合材料方案明确服务新能源产业，现有证据不足以细分具体能源转换路线，归入APP-10一级。")],
    "速智通科技": [
        mapping("APP-12", "B", "industry_chain_application", "高通量研发设备和服务面向工业涂料研发。", "材料研发平台明确服务工业涂料，归入功能薄膜与表面工程材料产业链。"),
        mapping("APP-14", "B", "industry_chain_application", "高通量研发设备和服务面向高端化妆品研发。", "材料研发平台明确服务消费端化妆品研发，归入消费与生活应用材料一级。"),
    ],
    "鸿泰鼎新": [mapping("APP-14-03", "A", "direct_application", "Lyocell再生纤维明确用于纺织领域。", "企业产品资料直接说明Lyocell纤维的纺织用途，APP-14-03边界与现有节点不重复。")],
    "微纳电子材料": [mapping("APP-01", "B", "industry_chain_application", "主营电子专用材料研发与销售。", "企业材料业务对象明确为电子材料产业链，现有证据不足以细分晶圆、封装或电子功能材料。")],
    "维桢新材": [mapping("APP-01", "B", "industry_chain_application", "主营电子专用材料制造。", "企业明确制造电子专用材料，按产业链对象归入半导体与先进封装材料一级。")],
    "亚美新材料": [mapping("APP-08", "A", "direct_application", "企业制造汽车零部件及配件。", "金属材料业务与汽车零部件制造在同一企业资料中明确，归入汽车及交通领域材料。")],
    "佳信新材": [mapping("APP-01-04", "A", "direct_application", "企业明确生产电子胶粘剂。", "电子胶粘剂的产品设计用途明确，归入电子功能材料二级节点。")],
    "封睿电子材料": [mapping("APP-01", "B", "industry_chain_application", "电子专用材料与电子专用设备业务明确。", "企业同时制造电子专用材料和设备，按产业链服务对象归入半导体与先进封装材料。")],
    "浙江绿能纤材": [mapping("APP-01", "B", "industry_chain_application", "企业制造电子专用材料和合成材料。", "材料产业链属性及电子行业服务对象均得到核实，归入APP-01一级。")],
    "载诚科技": [mapping("APP-14-02", "A", "direct_application", "核心产品为柔性导电薄膜和柔性纳米导电电极。", "产品设计用途直接对应柔性电子材料，归入APP-14-02。")],
    "赛美泰克": [mapping("APP-01", "B", "industry_chain_application", "研发电子专用材料并制造半导体器件专用设备。", "企业明确服务半导体材料制备产业链，归入APP-01一级。")],
    "绿锐新材料": [mapping("APP-04-03-05", "A", "direct_application", "纳米多孔中高熵合金电极用于碱性电解槽。", "产品与碱性电解槽电极用途直接对应电解水制氢电极材料。")],
    "拓荆字石": [mapping("APP-01", "B", "industry_chain_application", "研发电子专用材料并制造电子物理设备。", "企业材料和设备业务均明确服务电子产业链，归入APP-01一级。")],
    "启真光电": [mapping("APP-01", "B", "industry_chain_application", "主营电子专用材料研发。", "企业材料服务对象明确为电子产业链，证据不足以进一步细分。")],
    "武汉碳翁": [mapping("APP-03", "B", "industry_chain_application", "单壁碳纳米管企业参加并支持电池新能源全产业链峰会。", "企业产品和电池产业链活动形成交叉证据，归入新能源电池材料一级，不推断具体正负极环节。")],
    "沣锂科技": [mapping("APP-01", "B", "industry_chain_application", "企业主体已核实，主营电子专用材料研发。", "现有证据支持电子材料产业链归属，但不足以根据企业简称推断锂电用途。")],
    "国望高科": [mapping("APP-14-03", "A", "direct_application", "企业生产聚酯化纤，集团资料明确纺织服装原材料用途。", "化学纤维产品及纺织服装用途得到公开资料支持，归入APP-14-03。")],
    "深睿探索": [mapping("APP-01", "B", "industry_chain_application", "企业从事电子专用材料研发。", "材料边界及电子产业链服务对象已核实，归入APP-01一级。")],
    "银和创新材": [mapping("APP-01", "B", "industry_chain_application", "研发销售电子材料和电子专用材料。", "企业明确位于电子材料产业链，归入APP-01一级。")],
    "格纳应用": [mapping("APP-01", "B", "industry_chain_application", "制造半导体器件专用设备并研发电子专用材料。", "企业明确服务半导体材料研发制造环节，归入APP-01一级。")],
    "吉研新材料": [mapping("APP-02-04", "A", "direct_application", "企业明确制造和销售超导材料。", "核心产品直接对应现有超导材料二级节点。")],
    "思科赛": [mapping("APP-09", "B", "industry_chain_application", "官网显示医药中间体和材料技术平台业务。", "精细化工材料研发平台明确服务医药产业链，归入生物医疗应用一级，不描述为植入材料。")],
    "众山精密": [mapping("APP-14-02", "B", "direct_application", "融资资料明确其高精密金属材料服务消费电子供应链。", "产品与消费电子应用方向明确，归入智能穿戴与柔性电子材料节点。")],
    "先宁新材料": [mapping("APP-13-04", "B", "industry_chain_application", "企业开展碳纤维再生利用技术研发。", "研发对象直接属于循环再生材料产业链，归入APP-13-04。")],
    "聚蓝新材料": [mapping("APP-13", "B", "industry_chain_application", "企业提供生态环境材料、污染治理、再生资源和环保设备服务。", "材料与技术服务明确面向环境治理及资源循环，归入APP-13一级。")],
    "稀碳科技": [mapping("APP-03", "B", "industry_chain_application", "企业提供储能技术服务并开展新材料研发。", "材料技术业务主要服务储能产业，归入新能源电池材料一级，不推断具体电池材料品类。")],
    "工牛新材料": [mapping("APP-12-03", "A", "direct_application", "新型膜材料与气液分离纯净设备配套。", "膜材料的气体、液体分离设计用途明确，归入阻隔与分离膜。")],
    "欧科汀": [mapping("APP-10", "B", "industry_chain_application", "能源科技企业研发制造催化材料和高纯化合物。", "材料产品及服务对象明确位于能源转换产业链，现有证据不足以细分具体路线。")],
    "安与合科技": [mapping("APP-01", "B", "industry_chain_application", "无卤阻燃剂企业同时明确制造电子专用材料。", "材料业务明确服务电子产业链，归入APP-01一级。")],
    "启和新材料": [mapping("APP-01", "B", "industry_chain_application", "制造电子专用材料并销售光电子器件。", "材料边界和电子产业链服务对象明确，归入APP-01一级。")],
    "联素科材": [
        mapping("APP-01", "B", "direct_application", "企业披露先进功能材料面向电子信息市场。", "融资资料明确电子信息目标市场，归入APP-01一级。"),
        mapping("APP-10", "B", "direct_application", "企业披露高性能复合材料面向新能源市场。", "融资资料明确新能源目标市场，归入APP-10一级。"),
        mapping("APP-11", "B", "direct_application", "企业披露材料面向高端制造市场。", "融资资料明确高端制造目标市场，归入APP-11一级。"),
    ],
    "中科景合": [mapping("APP-03", "B", "industry_chain_application", "企业制造石墨碳材料并生产电池零配件。", "材料业务与电池零配件生产形成产业链关联，归入APP-03一级。")],
    "艾拓南方": [mapping("APP-14", "A", "direct_application", "加成型铂金硅胶明确用于成人健康消费产品。", "企业产品资料直接说明消费健康产品用途，归入APP-14一级；现有子节点均不能准确替代。")],
    "进化硅": [mapping("APP-13-04", "B", "direct_application", "以稻壳及稻壳灰生产生物基纳米二氧化硅。", "项目资料明确利用生物质废弃物生产材料，归入循环再生材料。")],
    "领翼智造": [mapping("APP-08", "A", "direct_application", "复合材料业务与汽车零部件、民用航空材料业务并列。", "企业公开业务直接连接汽车和航空应用，归入APP-08一级。")],
    "膜介领航": [mapping("APP-03", "B", "industry_chain_application", "新型膜材料企业同时研发电子材料并生产电池零配件。", "企业位于电池材料与零部件产业链，归入APP-03一级，不推断为具体隔膜。")],
    "睿纯科技": [mapping("APP-12-03", "B", "industry_chain_application", "销售新型膜材料并制造气液分离纯净设备。", "材料和设备均服务气液分离产业链，归入阻隔与分离膜。")],
}


PROVISIONAL: dict[str, list[dict[str, str]]] = {
    "集萃高合": [mapping("APP-11-03", "C", "reasonable_application_inference", "已确认特种合金研发制造，尚无具体终端客户资料。", "特种合金产品与高性能工业金属节点一致，但未核实终端应用，作为暂定分类。")],
    "博林高材": [mapping("APP-12", "C", "reasonable_application_inference", "企业明确制造新型膜材料，未披露膜的具体功能。", "产品形态支持功能薄膜一级归属，缺少用途细节，暂定为APP-12。")],
    "中材晶体": [
        mapping("APP-07-01", "C", "reasonable_application_inference", "产品包含氟化镁、硫化锌、硒化锌和闪烁晶体。", "多类人工晶体与光学晶体节点一致，但资料未说明本轮融资对应的主要终端，暂定归类。"),
        mapping("APP-11-01", "C", "reasonable_application_inference", "产品包含人工金刚石触媒和超硬材料制品。", "超硬材料产品与耐磨超硬应用方向一致，缺少客户用途核实，保留暂定标签。"),
    ],
    "信汇新": [mapping("APP-11-02", "C", "reasonable_application_inference", "已确认特种橡胶及弹性体业务。", "特种橡胶与耐腐蚀密封材料方向一致，但未取得具体密封应用证据，暂定分类。")],
    "核素新材料": [mapping("APP-12", "C", "reasonable_application_inference", "企业制造销售新型膜材料。", "产品形态支持APP-12一级，但膜功能和终端场景未披露。")],
    "浙江中硼新材料": [mapping("APP-11-02", "C", "reasonable_application_inference", "企业生产特种陶瓷制品。", "特种陶瓷与工业工程陶瓷方向一致，缺少终端应用确认，暂定分类。")],
    "太洋科技": [mapping("APP-11-03", "C", "reasonable_application_inference", "企业扩产铍基材料并提供高端特种材料定制加工。", "铍基和难熔金属材料与高性能工业金属方向一致，终端用途未核实，暂定分类。")],
    "昂迈创科技": [mapping("APP-11", "C", "reasonable_application_inference", "企业研发生产金属功能材料并加工机械零部件。", "产品与工业功能材料方向一致，但缺少具体设备或客户用途，暂定一级分类。")],
    "晋兴矿业": [mapping("APP-11", "C", "reasonable_application_inference", "企业提供耐火材料产销安装技术服务。", "耐火材料及安装服务主要面向工业装备场景，但缺少具体客户证据，暂定一级分类。")],
    "德信祥特材": [mapping("APP-08-02", "C", "reasonable_application_inference", "高性能纤维复合材料企业获得空天产业投资方支持。", "产品、企业布局和产业资本线索一致指向空天复材，尚无客户应用确认，暂定分类。")],
    "内蒙新金山": [mapping("APP-10", "C", "reasonable_application_inference", "大丝束碳纤维项目引入东方电气风电投资。", "碳纤维项目与风电产业资本形成一致线索，但没有叶片供货证据，暂定归入新型能源一级。")],
    "智聚未来": [mapping("APP-13", "C", "reasonable_application_inference", "企业研发生产生物基聚酰亚胺。", "生物基技术路线支持环境友好材料方向，但未核实降解性或终端应用，暂定APP-13一级。")],
    "赛珀新材料": [mapping("APP-01", "C", "reasonable_application_inference", "特种陶瓷项目由半导体材料链主旗下平台投资。", "特种陶瓷产品与半导体产业链投资关系形成一致线索，但缺少直接供货证明，暂定分类。")],
    "方格分子": [mapping("APP-12", "C", "reasonable_application_inference", "企业研发制造新型膜材料。", "产品形态支持功能薄膜一级，具体膜功能仍未披露。")],
    "佳膜环保": [mapping("APP-12-03", "C", "reasonable_application_inference", "企业研发生产PTFE微多孔膜。", "微多孔膜与分离过滤方向一致，但未取得具体介质或客户应用证据，暂定分类。")],
    "四川航大新材料": [mapping("APP-11-02", "C", "reasonable_application_inference", "企业制造特种陶瓷制品。", "特种陶瓷与工业工程陶瓷方向一致，缺少终端用途资料，暂定分类。")],
    "猛成科技": [mapping("APP-11-03", "C", "reasonable_application_inference", "企业研发生产高性能耐热特种合金。", "耐热合金产品与高性能工业金属方向一致，未核实具体装备应用，暂定分类。")],
    "墨岩新材料": [mapping("APP-03", "C", "reasonable_application_inference", "企业销售石墨材料并开展电池销售。", "石墨材料与电池业务同时存在，尚未确认石墨作为电池材料供货，暂定APP-03一级。")],
    "共跃星辰": [mapping("APP-01", "C", "reasonable_application_inference", "塑料制品制造与电子专用材料研发并存。", "两项业务形成电子材料应用线索，但缺少具体产品连接，暂定APP-01一级。")],
    "五匠智创": [mapping("APP-12-04", "C", "reasonable_application_inference", "企业研发覆层钢材和高端复合材料。", "覆层钢材与表面涂镀工程方向一致，缺少具体涂层和应用证据，暂定分类。")],
    "中源裕泽": [mapping("APP-13", "C", "reasonable_application_inference", "生物基材料业务用于绿色制造替代传统化工。", "技术路线支持环境友好材料方向，具体产品与终端未披露，暂定一级分类。")],
    "环洋新": [mapping("APP-11", "C", "reasonable_application_inference", "环氧氯丙烷及复合材料处于高端精细化工产业链。", "产品具有工业功能材料线索，但缺少具体下游配方和客户证据，暂定一级分类。")],
    "Fungifuture": [mapping("APP-14-03", "C", "reasonable_application_inference", "菌丝体材料平台开发菌皮、菌纸和菌浆。", "菌皮与菌纸产品和纺织时尚材料方向一致，终端商业应用尚未确认，暂定分类。")],
    "赛瑞克": [mapping("APP-13", "C", "reasonable_application_inference", "企业推进生物基FDCA产业化。", "生物基路线支持环境友好材料方向，但下游聚合物和终端用途尚未确认，暂定一级分类。")],
    "清协华和": [mapping("APP-08-04", "C", "reasonable_application_inference", "改性PEEK项目获得汽车产业资本参与。", "PEEK产品、性能改性和汽车产业资本线索一致，但尚无汽车客户应用确认，暂定分类。")],
}


APPROVED_TAXONOMY = {
    "APP-14": "消费与生活应用材料具有独立下游边界，可承接消费健康、纺织及柔性电子材料，不与医疗植入、汽车或半导体节点重复。",
    "APP-14-02": "节点限定智能穿戴与柔性电子材料；众山精密和载诚科技证据支持消费电子或柔性导电材料应用。",
    "APP-14-03": "节点限定皮革、纺织与时尚材料；Lyocell纤维、化学纤维和菌皮材料证据支持该边界。",
}


def derive_role(row: dict[str, str]) -> str:
    if row.get("business_role"):
        return row["business_role"]
    product = row.get("core_product", "")
    if "服务" in product:
        return "material_service"
    if "研发" in product and not any(word in product for word in ("制造", "生产")):
        return "material_research"
    if any(word in product for word in ("制造", "生产", "产销")):
        return "material_manufacturer"
    return "material_industry_related"


def stage_for(row: dict[str, str], basis: str) -> str:
    if basis == "reasonable_application_inference":
        return "R&D" if "研发" in row.get("core_product", "") else "product_design"
    if row.get("business_role") in {"material_research", "material_software", "material_equipment", "material_service"}:
        return "R&D"
    return "product_design"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    old_mappings = read_csv(CANONICAL / "APPLICATION_EVENT_MAPPINGS_V4.csv")
    old_other = read_csv(CANONICAL / "APPLICATION_OTHER_EVENTS_V4.csv")
    taxonomy = read_csv(CANONICAL / "APPLICATION_TAXONOMY_V2.csv")
    evidence = read_csv(TASK12 / "APPLICATION_TASK12_COMPANY_PRODUCT_EVIDENCE.csv")
    all_events = read_csv(EVENTS)
    event_by_id = {row["stable_event_id"]: row for row in all_events}
    evidence_by_id = {row["stable_event_id"]: row for row in evidence}
    taxonomy_by_id = {row["category_id"]: row for row in taxonomy}
    old_other_ids = {row["stable_event_id"] for row in old_other}

    assert len(old_other) == 97 and len(old_other_ids) == 97
    assert len({row["company_id"] for row in old_other}) == 91
    assert not (set(CONFIRMED) & set(PROVISIONAL))
    unknown_companies = (set(CONFIRMED) | set(PROVISIONAL)) - {row["company"] for row in old_other}
    assert not unknown_companies, unknown_companies

    taxonomy_v3: list[dict[str, object]] = []
    approval_rows: list[dict[str, object]] = []
    for row in taxonomy:
        updated: dict[str, object] = dict(row)
        if row["category_id"] in APPROVED_TAXONOMY:
            updated["approval_status"] = "approved"
            updated["source_version"] = "task13_v5"
            updated["website_status"] = "formal"
            approval_rows.append({
                "category_id": row["category_id"],
                "category_name": row["category_name"],
                "category_path": row["category_path"],
                "prior_status": row["approval_status"],
                "new_status": "approved",
                "approval_scope": "task13_special_review",
                "approval_reason": APPROVED_TAXONOMY[row["category_id"]],
                "overlap_review": "与APP-01电子材料、APP-08交通材料和APP-09医疗植入材料按终端场景区分；不替代这些现有节点。",
                "approval_date": COMPLETED_DATE,
            })
        taxonomy_v3.append(updated)
    taxonomy_v3_by_id = {row["category_id"]: row for row in taxonomy_v3}
    assert len(taxonomy_v3) == 310
    assert sum(row["approval_status"] == "approved" for row in taxonomy_v3) == sum(
        row["approval_status"] == "approved" for row in taxonomy
    ) + 3

    historical_fields = list(old_mappings[0])
    confidence_fields = [
        "classification_confidence", "classification_basis_type", "verification_status",
        "provisional_classification", "inference_reason", "business_role",
    ]
    mapping_fields = list(dict.fromkeys(historical_fields + confidence_fields))
    final_mappings: list[dict[str, object]] = []
    for row in old_mappings:
        event = event_by_id.get(row["stable_event_id"], {})
        augmented: dict[str, object] = dict(row)
        augmented.update({
            "classification_confidence": row.get("classification_confidence") or "A",
            "classification_basis_type": row.get("classification_basis_type") or "direct_application",
            "verification_status": "confirmed_classification",
            "provisional_classification": "no",
            "inference_reason": row.get("inference_reason", ""),
            "business_role": row.get("business_role") or event.get("business_role", ""),
        })
        final_mappings.append(augmented)

    reviews: list[dict[str, object]] = []
    boundary_rows: list[dict[str, object]] = []
    new_mappings: list[dict[str, object]] = []
    mapped_ids: set[str] = set()
    confirmed_ids: set[str] = set()
    provisional_ids: set[str] = set()

    for sequence, row in enumerate(old_other, 1):
        event_id = row["stable_event_id"]
        company = row["company"]
        evidence_row = evidence_by_id.get(event_id, {})
        decisions = CONFIRMED.get(company) or PROVISIONAL.get(company) or []
        if company in CONFIRMED:
            final_status = "confirmed_classification"
            confirmed_ids.add(event_id)
        elif company in PROVISIONAL:
            final_status = "provisional_classification"
            provisional_ids.add(event_id)
        elif row["material_boundary_status"] == "pending_boundary_review" and company in {
            "新泽熔创", "湘潭众创智联", "熵铜新材料", "乾丰新", "乐禾医药", "航聚新材料",
        }:
            final_status = "pending_boundary"
        else:
            final_status = "insufficient_evidence"

        if decisions:
            mapped_ids.add(event_id)
            mapping_type = "primary" if len(decisions) == 1 else "primary_pending_confirmation"
            for decision in decisions:
                node = taxonomy_v3_by_id[decision["category_id"]]
                evidence_url = evidence_row.get("evidence_url") or row.get("external_evidence_source_url") or row["source_url"]
                evidence_excerpt = evidence_row.get("evidence_excerpt") or row.get("summary") or row.get("core_product")
                evidence_title = evidence_row.get("evidence_title") or f"{company}历史公开资料"
                if company == "众山精密":
                    evidence_url = row["source_url"]
                    evidence_excerpt = row["summary"]
                    evidence_title = "众山精密融资及消费电子供应链资料"
                new_mappings.append({
                    "stable_event_id": event_id,
                    "company_id": row["company_id"],
                    "company": company,
                    "event_date": row["date"],
                    "round": row["round"],
                    "category_id": decision["category_id"],
                    "category_name": node["category_name"],
                    "category_path": node["category_path"],
                    "category_level": node["category_level"],
                    "mapping_type": mapping_type,
                    "primary_or_secondary": mapping_type,
                    "mapping_status": "formal_classified" if final_status == "confirmed_classification" else "provisional_classified",
                    "display_active": "yes",
                    "candidate_scope": "task13_final_closeout",
                    "source_task": "task_13",
                    "application_stage": stage_for(row, decision["classification_basis_type"]),
                    "evidence_url": evidence_url,
                    "evidence_title": evidence_title,
                    "evidence_excerpt": evidence_excerpt,
                    "evidence_level": decision["classification_confidence"],
                    "review_decision": final_status,
                    "task09_eligibility": "approved_for_task13",
                    "audit_status": "pass" if final_status == "confirmed_classification" else "provisional_pass",
                    "audit_reason": decision["classification_reason"],
                    "primary_pending_confirmation": "yes" if len(decisions) > 1 else "no",
                    "company_name": company,
                    "application_product": row["core_product"] or row["main_material"],
                    "downstream_application": decision["downstream_clue"],
                    "evidence_date": evidence_row.get("evidence_date", ""),
                    "review_status": final_status,
                    "classification_reason": decision["classification_reason"],
                    "classification_confidence": decision["classification_confidence"],
                    "classification_basis_type": decision["classification_basis_type"],
                    "verification_status": final_status,
                    "provisional_classification": "yes" if final_status == "provisional_classification" else "no",
                    "inference_reason": decision["classification_reason"] if final_status == "provisional_classification" else "",
                    "business_role": derive_role(row),
                })

        known_business = f"{row['company_full']}；{derive_role(row)}。"
        known_product = row["core_product"] or row["main_material"] or "具体材料产品仍待核验"
        if decisions:
            application_clue = "；".join(item["downstream_clue"] for item in decisions)
            suggested_path = " | ".join(taxonomy_v3_by_id[item["category_id"]]["category_path"] for item in decisions)
            confidence = decisions[0]["classification_confidence"]
            solution = "复用历史主体和产品证据，按新准入规则完成直接、产业链相关或合理推断分类。"
            final_reason = "；".join(item["classification_reason"] for item in decisions)
        else:
            application_clue = (
                f"现有资料仅确认{known_product}，未形成特定下游行业、客户或设计用途的可靠连接。"
            )
            suggested_path = "无法可靠建议分类路径（保留Other）"
            confidence = "D"
            if final_status == "pending_boundary":
                solution = "需先取得实际材料产品、研发项目或材料产业链客户资料，再判断应用分类。"
                final_reason = f"{company}当前公开资料以宽泛经营范围或融资记录为主，尚不能确认实际材料产业链业务。"
            else:
                solution = "需要产品目录、客户项目、政府项目或专利正文明确连接具体下游应用；不以材料一般用途代替企业用途。"
                final_reason = f"{company}已知产品为{known_product}，但该产品可能覆盖多个应用方向，现有证据不能选择其中一个节点。"
        reviews.append({
            "sequence": sequence,
            "stable_event_id": event_id,
            "company_id": row["company_id"],
            "company": company,
            "event_date": row["date"],
            "known_business": known_business,
            "known_material_product_or_service": known_product,
            "known_downstream_application_clue": application_clue,
            "evidence_url": evidence_row.get("evidence_url") or row.get("external_evidence_source_url") or row["source_url"],
            "evidence_title": evidence_row.get("evidence_title") or "历史融资及企业资料",
            "evidence_excerpt": evidence_row.get("evidence_excerpt") or row.get("summary") or row.get("core_product"),
            "prior_unresolved_reason": row["unclassified_reason"],
            "task13_resolution_method": solution,
            "suggested_category_path": suggested_path,
            "classification_confidence": confidence,
            "classification_basis_type": decisions[0]["classification_basis_type"] if decisions else "insufficient",
            "verification_status": final_status,
            "application_stage": stage_for(row, decisions[0]["classification_basis_type"]) if decisions else "theoretical_only",
            "inference_reason": final_reason,
            "business_role": derive_role(row),
            "final_reason": final_reason,
            "completed_date": COMPLETED_DATE,
        })

        if row["material_boundary_status"] == "pending_boundary_review":
            latest_boundary = "confirmed_material_chain" if final_status in {
                "confirmed_classification", "provisional_classification", "insufficient_evidence",
            } and company not in {"新泽熔创", "湘潭众创智联", "熵铜新材料", "乾丰新", "乐禾医药", "航聚新材料"} else "pending_boundary"
            boundary_rows.append({
                "stable_event_id": event_id,
                "company_id": row["company_id"],
                "company": company,
                "original_material_boundary_status": row["material_boundary_status"],
                "task13_boundary_decision": latest_boundary,
                "verified_business_role": derive_role(row) if latest_boundary == "confirmed_material_chain" else "",
                "boundary_evidence_url": evidence_row.get("evidence_url") or row.get("external_evidence_source_url") or row["source_url"],
                "boundary_reason": (
                    f"公开资料确认{known_product}及材料产业链业务。" if latest_boundary == "confirmed_material_chain"
                    else f"公开资料仍不能确认{company}的实际材料产品或持续材料产业链业务。"
                ),
                "v5_material_data_changed": "no",
            })

    assert confirmed_ids.isdisjoint(provisional_ids)
    assert len(reviews) == 97 and len(boundary_rows) == 19
    assert mapped_ids == confirmed_ids | provisional_ids
    assert not (mapped_ids - old_other_ids)
    final_mappings.extend(new_mappings)

    remaining_other: list[dict[str, object]] = []
    review_by_id = {row["stable_event_id"]: row for row in reviews}
    for row in old_other:
        if row["stable_event_id"] in mapped_ids:
            continue
        review = review_by_id[row["stable_event_id"]]
        updated: dict[str, object] = dict(row)
        updated["unclassified_reason_code"] = (
            "PENDING_BOUNDARY" if review["verification_status"] == "pending_boundary" else "INSUFFICIENT_EVIDENCE"
        )
        updated["unclassified_reason"] = review["final_reason"]
        updated["display_group"] = "其他（待进一步分类）"
        remaining_other.append(updated)

    final_fields = list(dict.fromkeys(mapping_fields + list(new_mappings[0])))
    write_csv(OUT / "APPLICATION_TASK13_97_EVENT_REVIEW.csv", reviews, list(reviews[0]))
    write_csv(OUT / "APPLICATION_TASK13_NEW_MAPPINGS.csv", new_mappings, list(new_mappings[0]))
    write_csv(OUT / "APPLICATION_TASK13_REMAINING_OTHER.csv", remaining_other, list(remaining_other[0]))
    write_csv(OUT / "APPLICATION_TASK13_BOUNDARY_REVIEW.csv", boundary_rows, list(boundary_rows[0]))
    write_csv(OUT / "APPLICATION_TASK13_TAXONOMY_APPROVAL.csv", approval_rows, list(approval_rows[0]))

    CANONICAL.mkdir(parents=True, exist_ok=True)
    write_csv(CANONICAL / "APPLICATION_EVENT_MAPPINGS_V5.csv", final_mappings, final_fields)
    write_csv(CANONICAL / "APPLICATION_OTHER_EVENTS_V5.csv", remaining_other, list(remaining_other[0]))
    write_csv(CANONICAL / "APPLICATION_TAXONOMY_V3.csv", taxonomy_v3, list(taxonomy_v3[0]))

    active = [row for row in final_mappings if row.get("display_active") == "yes"]
    active_counts = Counter(row["stable_event_id"] for row in active)
    all_confirmed_ids = {
        row["stable_event_id"] for row in active if row.get("verification_status") == "confirmed_classification"
    }
    all_provisional_ids = {
        row["stable_event_id"] for row in active if row.get("verification_status") == "provisional_classification"
    }
    remaining_ids = {row["stable_event_id"] for row in remaining_other}
    assert not (all_confirmed_ids & all_provisional_ids or all_confirmed_ids & remaining_ids or all_provisional_ids & remaining_ids)
    assert len(all_confirmed_ids | all_provisional_ids | remaining_ids) == 558

    confidence_review: list[dict[str, object]] = []
    mappings_by_event: dict[str, list[dict[str, object]]] = {}
    for row in active:
        mappings_by_event.setdefault(str(row["stable_event_id"]), []).append(row)
    for event in all_events:
        event_id = event["stable_event_id"]
        if event.get("material_boundary_status") == "out_of_scope":
            continue
        items = mappings_by_event.get(event_id, [])
        if event_id in all_confirmed_ids:
            status = "confirmed_classification"
            confidence = max((str(item.get("classification_confidence") or "A") for item in items), default="A")
        elif event_id in all_provisional_ids:
            status = "provisional_classification"
            confidence = "C"
        else:
            review = review_by_id.get(event_id, {})
            status = str(review.get("verification_status") or "insufficient_evidence")
            confidence = "D"
        confidence_review.append({
            "stable_event_id": event_id,
            "company_id": event["company_id"],
            "company": event["company"],
            "event_date": event["date"],
            "verification_status": status,
            "classification_confidence": confidence,
            "category_ids": " | ".join(sorted(str(item["category_id"]) for item in items)),
            "mapping_count": len(items),
            "classification_basis_types": " | ".join(sorted({str(item.get("classification_basis_type") or "direct_application") for item in items})),
            "business_role": event.get("business_role", "") or str(review_by_id.get(event_id, {}).get("business_role", "")),
            "review_source": "task_13" if event_id in old_other_ids else "historical_approved_mapping",
        })
    assert len(confidence_review) == 558
    write_csv(CANONICAL / "APPLICATION_CONFIDENCE_REVIEW_V5.csv", confidence_review, list(confidence_review[0]))

    version = {
        "version": "task13-v5",
        "published_date": COMPLETED_DATE,
        "effective_events": 558,
        "confirmed_classified_events": len(all_confirmed_ids),
        "provisional_classified_events": len(all_provisional_ids),
        "other_events": len(remaining_ids),
        "active_mappings": len(active),
        "multi_application_events": sum(value > 1 for value in active_counts.values()),
        "taxonomy_nodes": len(taxonomy_v3),
        "approved_taxonomy_nodes": sum(row["approval_status"] == "approved" for row in taxonomy_v3),
        "source_task": "work/materials/application_classification/task_13",
        "confidence_policy": "S/A/B are confirmed; C is provisional; D remains Other.",
        "taxonomy_policy": "APP-14, APP-14-02 and APP-14-03 approved after special boundary review; all other pending nodes unchanged.",
    }
    (CANONICAL / "APPLICATION_DATA_VERSION.json").write_text(
        json.dumps(version, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    reconciliation = [
        {"metric": "effective_events", "before": 558, "after": 558, "delta": 0},
        {"metric": "confirmed_classified_events", "before": 461, "after": len(all_confirmed_ids), "delta": len(all_confirmed_ids) - 461},
        {"metric": "provisional_classified_events", "before": 0, "after": len(all_provisional_ids), "delta": len(all_provisional_ids)},
        {"metric": "other_events", "before": 97, "after": len(remaining_ids), "delta": len(remaining_ids) - 97},
        {"metric": "active_mappings", "before": 523, "after": len(active), "delta": len(active) - 523},
        {"metric": "multi_application_events", "before": 55, "after": sum(value > 1 for value in active_counts.values()), "delta": sum(value > 1 for value in active_counts.values()) - 55},
        {"metric": "taxonomy_nodes", "before": 310, "after": len(taxonomy_v3), "delta": 0},
        {"metric": "approved_taxonomy_nodes_added", "before": 0, "after": 3, "delta": 3},
        {"metric": "task13_reviewed_events", "before": 0, "after": 97, "delta": 97},
    ]
    write_csv(OUT / "APPLICATION_TASK13_RECONCILIATION.csv", reconciliation, list(reconciliation[0]))
    print({
        "reviewed": len(reviews),
        "new_confirmed_events": len(confirmed_ids),
        "new_provisional_events": len(provisional_ids),
        "remaining_other": len(remaining_ids),
        "new_mappings": len(new_mappings),
        "confirmed_total": len(all_confirmed_ids),
        "provisional_total": len(all_provisional_ids),
        "active_mappings": len(active),
        "multi_application_events": sum(value > 1 for value in active_counts.values()),
    })


if __name__ == "__main__":
    main()
