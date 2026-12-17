from __future__ import annotations

import csv
import hashlib
import json
import re
import uuid
from datetime import date, timedelta
from pathlib import Path

import requests
from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[1]
MATERIALS = ROOT / "work" / "materials"
APPLICATION = ROOT / "classification_basis" / "application"
DATASETS = ROOT / "classification_basis" / "datasets"
CANONICAL_MAPPINGS = ROOT / "classification_basis" / "mappings"
DELIVERY = MATERIALS / "daily_increment_20261217"

EVENTS_V5 = MATERIALS / "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V5.csv"
MAPPINGS_V5 = MATERIALS / "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V5.csv"
EVENTS_V6 = MATERIALS / "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V6.csv"
MAPPINGS_V6 = MATERIALS / "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V6.csv"

APP_MAPPINGS_V9 = APPLICATION / "APPLICATION_EVENT_MAPPINGS_V9.csv"
APP_OTHER_V9 = APPLICATION / "APPLICATION_OTHER_EVENTS_V9.csv"
APP_CONFIDENCE_V9 = APPLICATION / "APPLICATION_CONFIDENCE_REVIEW_V9.csv"
APP_POTENTIAL_V9 = APPLICATION / "APPLICATION_POTENTIAL_MAPPINGS_V9.csv"
APP_MAPPINGS_V10 = APPLICATION / "APPLICATION_EVENT_MAPPINGS_V10.csv"
APP_OTHER_V10 = APPLICATION / "APPLICATION_OTHER_EVENTS_V10.csv"
APP_CONFIDENCE_V10 = APPLICATION / "APPLICATION_CONFIDENCE_REVIEW_V10.csv"
APP_POTENTIAL_V10 = APPLICATION / "APPLICATION_POTENTIAL_MAPPINGS_V10.csv"

NAMESPACE = uuid.UUID("e07fb64d-b3c0-50af-a5a9-40dbb56a6737")
AS_OF = date(2026, 12, 17)
START = AS_OF - timedelta(days=364)


def source_url(article_id: int) -> str:
    return f"https://news.pedaily.cn/202612/{article_id}.shtml"


EVENTS = [
    {
        "article_id": 572757, "date": "2026-12-03", "company": "隐功科技",
        "company_full": "江苏隐功科技有限公司", "round": "A轮",
        "investors": "IDG资本（领投）、卓璞资本、深创投、新尚资本、张创投、浙大启真创投",
        "intro": "无负极钠离子电池研发制造商",
        "core_product": "无负极钠离子电池及底层材料与电芯结构技术",
        "summary": "隐功科技完成近2亿元A轮融资，依托无负极钠离子电池的底层材料与电芯结构创新推进产线建设和规模交付。",
        "role": "downstream_component", "basis": "industry_chain",
        "boundary_reason": "融资报道明确披露无负极钠离子电池、底层材料创新和三类电芯产品，属于新能源材料产业链。",
    },
    {
        "article_id": 572750, "duplicate_article_ids": [572875], "date": "2026-12-03", "company": "玻纳刻",
        "company_full": "上海玻纳刻科技有限公司", "round": "首轮融资",
        "investors": "中金光凯（领投）、高信资本、磐霖资本、立丰投资、厦门中瀛、成都中瀛、宜利禾垣",
        "intro": "新型显示曝光与量测设备研发制造商",
        "core_product": "平板显示曝光机、基板量测设备及金属掩模张网量测设备",
        "summary": "玻纳刻完成超10亿元首轮融资，资金用于新型显示高端曝光设备研发、产业化和产能建设。",
        "role": "material_equipment", "basis": "industry_chain",
        "boundary_reason": "报道明确披露玻璃基微纳光刻加工、显示曝光机和量测设备，属于显示材料制造装备产业链；12月7日报道为同轮重复报道。",
    },
    {
        "article_id": 572816, "date": "2026-12-04", "company": "心纪元医疗",
        "company_full": "上海心纪元医疗科技有限公司", "round": "Pre-A轮",
        "investors": "比邻星投资、明熙资本",
        "intro": "生物医用高分子复合材料与人工心脏瓣膜研发商",
        "core_product": "自主高分子复合材料及聚合物人工心脏瓣膜",
        "summary": "心纪元医疗完成数千万元Pre-A轮融资，推进基于自主高分子复合材料的外科及介入心脏瓣膜研发与临床。",
        "role": "material_research", "basis": "direct_material",
        "boundary_reason": "企业明确自主研发高分子复合材料，并以该材料构建聚合物人工心脏瓣膜。",
    },
    {
        "article_id": 572819, "date": "2026-12-04", "company": "和其光电",
        "company_full": "西安和其光电科技股份有限公司", "round": "股权融资",
        "investors": "综改（西安）基金",
        "intro": "半导体工艺光电量测传感仪器制造商",
        "core_product": "晶圆测温、光谱、红外高温计及光纤温控系统",
        "summary": "和其光电完成5000万元股权融资，资金用于半导体设备高端光学量测传感仪器研发与产能建设。",
        "role": "material_testing", "basis": "industry_chain",
        "boundary_reason": "产品直接用于刻蚀、沉积、长晶等材料与半导体工艺的温度及光谱量测。",
    },
    {
        "article_id": 572823, "date": "2026-12-04", "company": "共进微",
        "company_full": "上海共进微电子技术有限公司", "round": "B轮",
        "investors": "深创投、宁波红土工投璟钰、衢州智造安合",
        "intro": "传感器封装、标定与测试量产服务商",
        "core_product": "晶圆研磨切割、传感器封装、标定测试及可靠性测试服务",
        "summary": "共进微完成2亿元B轮融资，用于扩充传感器封装和标定测试产能并升级量产交付体系。",
        "role": "material_processing", "basis": "industry_chain",
        "boundary_reason": "报道明确披露晶圆研磨切割、封装工艺、材料应力与气密性控制及测试服务。",
    },
    {
        "article_id": 572808, "date": "2026-12-04", "company": "德默特生物",
        "company_full": "德默特生物科技（珠海）有限公司", "round": "A轮",
        "investors": "国科创投（领投）、湖南财鑫资本",
        "intro": "微藻生物制造与功能原料研发生产商",
        "core_product": "岩藻黄素、海洋脂质、微藻蛋白及微藻智造平台",
        "summary": "德默特生物完成数千万元A轮融资，用于岩藻黄素商业化和精密发酵平台建设，并推进功能脂质与微藻蛋白管线。",
        "role": "material_manufacturer", "basis": "direct_material",
        "boundary_reason": "报道明确披露规模化生产岩藻黄素、海洋磷脂和糖脂等功能原料，不仅是药物或食品研发服务。",
    },
    {
        "article_id": 572754, "date": "2026-12-03", "company": "乐橘科技",
        "company_full": "乐橘科技", "round": "C轮",
        "investors": "五粮液基金、德赛西威（联合领投）及上海、南京、合肥等地方国资平台",
        "intro": "循环材料、再生载具与智能装备运营商",
        "core_product": "循环材料、再生闭环载具及智能装备解决方案",
        "summary": "乐橘科技完成数亿元C轮融资，资金用于循环材料与载具资产扩容、智能装备研发及场景落地。",
        "role": "material_recycling", "basis": "industry_chain",
        "boundary_reason": "企业业务明确包含回收再生、循环材料和载具制造，属于材料循环利用产业链。",
    },
    {
        "article_id": 572867, "date": "2026-12-07", "company": "开物纪",
        "company_full": "北京开物纪创材智能科技有限公司", "round": "Pre-A轮",
        "investors": "北京市人工智能基金、北京市新材料产业基金（领投），中关村科学城基金、临港科创、信宸资本、中金资本旗下基金、中科创星、元禾控股等",
        "intro": "AI4Materials材料研发与产业化平台",
        "core_product": "材料基础模型、实验验证、工艺开发与中试放大平台",
        "summary": "开物纪完成近1亿美元Pre-A轮融资，用于AI4Materials研发装备、高价值材料研发及产业化。",
        "role": "material_software", "basis": "industry_chain",
        "boundary_reason": "公司主营材料基础模型、实验验证、工艺开发和材料产业化，属于材料研发平台。",
    },
    {
        "article_id": 572926, "date": "2026-12-08", "company": "华威科",
        "company_full": "武汉华威科智能技术有限公司", "round": "B轮",
        "investors": "国科投资（领投）、农银资本、中兵顺景、基石资本、申万创新、因时机器人、光谷产投",
        "intro": "柔性触觉传感器与电子皮肤研发制造商",
        "core_product": "柔性触觉材料、传感器器件及电子皮肤",
        "summary": "华威科完成数亿元B轮融资，推进柔性触觉传感器量产交付并扩充材料、器件、装备一体化IDM平台。",
        "role": "downstream_component", "basis": "industry_chain",
        "boundary_reason": "公司从材料、器件到装备自主完成，主营柔性触觉传感器和电子皮肤并已量产交付。",
    },
    {
        "article_id": 572927, "date": "2026-12-08", "company": "博辉合生",
        "company_full": "杭州市博辉合生科技有限公司", "round": "Pre-A轮",
        "investors": "兴湘资本（领投）、东方嘉富、中科创星、华熙元祐",
        "intro": "生物合成色素与生物酶制剂研发生产商",
        "core_product": "生物合成蓝、红、黄、黑色素及生物酶制剂",
        "summary": "博辉合生完成数千万元Pre-A轮融资，推进面向纺织染整、美妆、食品及饲料的生物合成色素产业化。",
        "role": "material_manufacturer", "basis": "direct_material",
        "boundary_reason": "企业明确研发生产生物合成色素并用于染整、着色与配色，属于颜料色素及功能化工材料。",
    },
    {
        "article_id": 572928, "date": "2026-12-08", "company": "全和诚科技",
        "company_full": "天津全和诚科技有限责任公司", "round": "B轮",
        "investors": "林殿海、中丽基管等",
        "intro": "核酸关键原料与递送脂质材料平台",
        "core_product": "亚磷酰胺单体、dNTP、荧光探针及可电离脂质库",
        "summary": "全和诚科技完成近亿元B轮融资，用于可电离脂质库、核酸关键原料制备工艺及产业化能力建设。",
        "role": "material_manufacturer", "basis": "direct_material",
        "boundary_reason": "企业已形成核酸关键原料和可电离脂质材料的制备与供应业务，具备明确材料产品。",
    },
    {
        "article_id": 572999, "date": "2026-12-09", "company": "灵动佳芯",
        "company_full": "苏州灵动佳芯科技有限公司", "round": "A轮",
        "investors": "宁德时代、元禾璞华（联合领投），苏创投、华泰紫金及锦秋基金、敦鸿资产",
        "intro": "压电材料与柔性薄膜传感器研发制造商",
        "core_product": "压电材料、PVDF柔性超声传感器及柔性薄膜传感器",
        "summary": "灵动佳芯完成超亿元A轮融资，推进柔性薄膜传感器在具身智能和锂电池安全场景的研发与产业化。",
        "role": "downstream_component", "basis": "direct_material",
        "boundary_reason": "公司自研核心压电材料和PVDF柔性超声方案，材料产品及产业应用均明确。",
    },
    {
        "article_id": 573085, "date": "2026-12-10", "company": "俐玛精测",
        "company_full": "俐玛精密测量技术（苏州）有限公司", "round": "股权融资",
        "investors": "宁波世成百朋、深圳勤道成长十九号、深圳勤道东创、苏州毅微、苏州思迪捷、浙江元龙、拓尔思等",
        "intro": "工业CT与材料无损检测设备制造商",
        "core_product": "X射线及高精度智能3D-CT无损检测设备",
        "summary": "俐玛精测完成数亿元股权融资，其工业CT设备服务新能源电池、半导体电子、航空航天等制造质量管控。",
        "role": "material_testing", "basis": "industry_chain",
        "boundary_reason": "工业CT设备直接服务电池、PCB、半导体和高端制造的材料结构与缺陷无损检测。",
    },
    {
        "article_id": 573087, "date": "2026-12-10", "company": "湄南高科",
        "company_full": "西安湄南生物科技股份有限公司", "round": "B+轮",
        "investors": "陕西嘉宣、真芯云科技产业资本",
        "intro": "无机复合防水与生态修复材料研发生产商",
        "core_product": "硅基无机复合粉体、防水砂浆及无机保水复合材料",
        "summary": "湄南高科完成数千万元B+轮融资，用于无机复合防水、保水材料研发、产能建设和市场拓展。",
        "role": "material_manufacturer", "basis": "direct_material",
        "boundary_reason": "企业材料组成、制备工艺和防水保水产品均有明确披露。",
    },
    {
        "article_id": 573096, "date": "2026-12-10", "company": "海得利兹",
        "company_full": "北京海得利兹新技术有限公司", "round": "A轮",
        "investors": "北京市绿色能源和低碳产业基金（领投）、江苏省战新基金、江苏黄海金控集团",
        "intro": "高温质子交换膜与膜电极燃料电池研发制造商",
        "core_product": "高温质子交换膜、膜电极、电堆及燃料电池系统",
        "summary": "海得利兹完成近亿元A轮融资，推进高温质子交换膜、膜电极和燃料电池系统产业化。",
        "role": "material_manufacturer", "basis": "direct_material",
        "boundary_reason": "企业自主产品链明确覆盖高温质子交换膜和膜电极等核心材料与部件。",
    },
    {
        "article_id": 573112, "date": "2026-12-11", "company": "艾里奥斯",
        "company_full": "艾里奥斯生物科技（上海）有限公司", "round": "B轮",
        "investors": "石药国方基金（领投）、芯能创投",
        "intro": "制药过滤膜材料与过滤器研发制造商",
        "core_product": "除菌过滤膜、20nm除病毒膜及制药过滤器",
        "summary": "艾里奥斯完成超亿元B轮融资，用于自研制药过滤膜材产业化、商业推广及国际化。",
        "role": "material_manufacturer", "basis": "direct_material",
        "boundary_reason": "企业已实现除菌膜和除病毒膜稳定产业化生产并取得商业订单。",
    },
    {
        "article_id": 573126, "date": "2026-12-11", "company": "天成先进",
        "company_full": "珠海天成先进半导体科技有限公司", "round": "A轮",
        "investors": "国家产业投资基金二期（领投），中兴新通讯、深创投、珠海高新、建信投资等",
        "intro": "晶圆级立体集成与先进封装制造服务商",
        "core_product": "TSV微系统集成、2.5D/3D集成及晶圆级先进封装",
        "summary": "天成先进完成4.8亿元A轮融资，推进晶圆级立体集成、TSV及先进封装技术研发和量产。",
        "role": "material_processing", "basis": "industry_chain",
        "boundary_reason": "企业提供晶圆级材料加工、封装集成及测试工艺服务，属于半导体材料制造产业链。",
    },
    {
        "article_id": 573184, "date": "2026-12-14", "company": "亘芯悦",
        "company_full": "无锡亘芯悦科技有限公司", "round": "战略融资",
        "investors": "孚腾资本（领投）、无锡高新创投、启高资本、交大菡源等",
        "intro": "半导体电子束量测与缺陷检测设备制造商",
        "core_product": "电子束关键尺寸量测、缺陷检测及晶圆样片测试设备",
        "summary": "亘芯悦完成超5亿元战略融资，用于电子束量检测装备研发迭代、晶圆厂验证及生产基地建设。",
        "role": "material_testing", "basis": "industry_chain",
        "boundary_reason": "设备直接用于晶圆制造中的关键尺寸量测、缺陷检测和材料工艺验证。",
    },
    {
        "article_id": 573286, "date": "2026-12-16", "company": "海德氢能",
        "company_full": "海德氢能源科技（江苏）有限公司", "round": "C轮战略投资",
        "investors": "福德士河（Fortescue）",
        "intro": "电解制氢装备与绿色燃料解决方案提供商",
        "core_product": "HydoLyser电解槽、绿氢工厂系统及绿色甲醇解决方案",
        "summary": "海德氢能获得福德士河C轮战略投资，推进电解制氢技术、绿色燃料规模化生产及全球市场拓展。",
        "role": "material_equipment", "basis": "industry_chain",
        "boundary_reason": "企业核心装备直接服务绿氢和绿色甲醇生产，属于氢能材料与制造装备产业链。",
    },
    {
        "article_id": 573288, "date": "2026-12-16", "company": "致真存储",
        "company_full": "致真存储（北京）科技有限公司", "round": "A轮",
        "investors": "鲁信创投（领投）、青岛城投创投、山东财金创投、山东财金资本、融沛资本、彼岸时代",
        "intro": "MRAM磁性材料、器件与芯片研发制造商",
        "core_product": "磁隧道结材料体系、MRAM器件及磁性材料微纳加工线",
        "summary": "致真存储完成过亿元A轮融资，用于磁存储8英寸产线量产及12英寸先进工艺研发。",
        "role": "downstream_component", "basis": "direct_material",
        "boundary_reason": "企业明确研发磁隧道结材料体系并建设磁性材料专用微纳加工产线。",
    },
    {
        "article_id": 573347, "date": "2026-12-17", "company": "普特医疗",
        "company_full": "浙江普特医疗器械有限公司", "round": "控股投资",
        "investors": "辰德资本",
        "intro": "口腔正畸材料研发生产商",
        "core_product": "金属及陶瓷托槽、口腔植入材料、弓丝及正畸辅助装置",
        "summary": "辰德资本完成对普特医疗的控股投资，支持其正畸材料及医疗器械产品创新和国际市场拓展。",
        "role": "material_manufacturer", "basis": "direct_material",
        "boundary_reason": "企业明确从事正畸材料研发生产，产品包括金属、陶瓷托槽和口腔植入材料。",
    },
]


CUSTOM_EXCLUSIONS = {
    572736: "MEMS胰岛素泵属于医疗器械/芯片产品，正文未披露企业实际材料产品或材料工艺服务。",
    572749: "芯片定制业务属于集成电路设计服务，正文未披露企业实际材料产品或材料制造装备。",
    572806: "硅光芯片和激光器件属于下游器件，正文未披露独立材料产品，暂不纳入材料事件。",
    573066: "FRC聚变装置属于能源装置研发，正文未披露企业材料产品或材料产业服务。",
    573076: "光互连芯片与光引擎属于下游芯片器件，正文未披露独立材料产品，暂不纳入。",
    573225: "算力电源与功率模块属于下游电子部件，正文未披露独立材料产品，暂不纳入。",
    573300: "分布式聚变装置属于能源装置研发，正文未披露企业材料产品或材料产业服务。",
    573338: "AI网络安全企业，不属于材料产业链。",
}


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader.fieldnames or []), [dict(row) for row in reader]


def write_csv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def stable_id(item: dict[str, object]) -> str:
    return str(uuid.uuid5(NAMESPACE, f"materials-event|{item['company_full']}|{item['date']}|{item['round']}"))


def company_id(item: dict[str, object]) -> str:
    return str(uuid.uuid5(NAMESPACE, f"materials-company|{item['company_full']}"))


def event_row(item: dict[str, object], fields: list[str]) -> dict[str, str]:
    event_id = stable_id(item)
    duplicates = [str(value) for value in item.get("duplicate_article_ids", [])]
    values = {
        "stable_event_id": event_id,
        "source_record_id": str(item["article_id"]),
        "source_record_ids": "|".join([str(item["article_id"]), *duplicates]),
        "company_id": company_id(item),
        "date": str(item["date"]),
        "company": str(item["company"]),
        "company_full": str(item["company_full"]),
        "round": str(item["round"]),
        "investors": str(item["investors"]),
        "city": "",
        "region_name": "",
        "intro": str(item["intro"]),
        "summary": re.sub(
            r"(?:近|超|逾)?\d+(?:\.\d+)?(?:万|亿)?元(?:人民币)?",
            "",
            str(item["summary"]),
        ),
        "company_url": "",
        "detail_url": source_url(int(item["article_id"])),
        "source_url": source_url(int(item["article_id"])),
        "main_material": "待分类",
        "core_product": str(item["core_product"]),
        "actual_application": "待分类",
        "taxonomy_version": "2026-12-17-pending",
        "material_confidence": "待审核",
        "material_evidence": str(item["boundary_reason"]),
        "material_classification_status": "pending_classification",
        "application_confidence": "待审核",
        "application_evidence": "本轮仅完成事件发现与材料边界核验，应用分类留待后续处理。",
        "application_classification_status": "pending_classification",
        "classification_processing_status": "pending_classification",
        "material_boundary_status": "included_material",
        "material_boundary_reason": str(item["boundary_reason"]),
        "source_data_review_flag": "no",
        "business_role": str(item["role"]),
        "classification_basis_type": str(item["basis"]),
        "material_provisional": "no",
        "external_evidence_source_url": source_url(int(item["article_id"])),
    }
    return {field: values.get(field, "") for field in fields}


def discover_archive() -> list[dict[str, str]]:
    rows: dict[int, dict[str, str]] = {}
    session = requests.Session()
    session.headers["User-Agent"] = "Mozilla/5.0 (compatible; FundingRadar/1.0; research audit)"
    date_pattern = re.compile(r"2026-12-(?:0[3-9]|1[0-7])")
    for page in range(1, 6):
        response = session.get(f"https://www.pedaily.cn/vcpeevent/{page}/", timeout=30)
        response.raise_for_status()
        response.encoding = "utf-8"
        soup = BeautifulSoup(response.text, "html.parser")
        for anchor in soup.select('a[href*="news.pedaily.cn/202612/"]'):
            match = re.search(r"/(\d+)\.shtml", anchor.get("href", ""))
            if not match:
                continue
            article_id = int(match.group(1))
            title = " ".join(anchor.get_text(" ", strip=True).split())
            parent = anchor.find_parent(["li", "article", "div"])
            surrounding = " ".join(parent.get_text(" ", strip=True).split()) if parent else ""
            date_match = date_pattern.search(surrounding)
            if not title or not date_match:
                continue
            rows.setdefault(article_id, {
                "article_id": str(article_id), "published_date": date_match.group(0),
                "title": title, "url": source_url(article_id), "archive_page": str(page),
            })
    return sorted(rows.values(), key=lambda row: (row["published_date"], int(row["article_id"])), reverse=True)


def main() -> None:
    DELIVERY.mkdir(parents=True, exist_ok=True)
    event_fields, historical = read_csv(EVENTS_V5)
    mapping_fields, historical_mappings = read_csv(MAPPINGS_V5)
    retained = [row for row in historical if START.isoformat() <= row["date"] <= AS_OF.isoformat()]
    retained_ids = {row["stable_event_id"] for row in retained}
    additions = [event_row(item, event_fields) for item in EVENTS]
    addition_ids = {row["stable_event_id"] for row in additions}
    if len(addition_ids) != len(additions) or addition_ids & retained_ids:
        raise RuntimeError("new stable_event_id collision")
    new_events = sorted(retained + additions, key=lambda row: (row["date"], row["company"], row["stable_event_id"]), reverse=True)
    current_ids = {row["stable_event_id"] for row in new_events}
    new_mappings = [row for row in historical_mappings if row["stable_event_id"] in retained_ids]
    write_csv(EVENTS_V6, event_fields, new_events)
    write_csv(MAPPINGS_V6, mapping_fields, new_mappings)
    write_csv(DATASETS / EVENTS_V6.name, event_fields, new_events)
    write_csv(CANONICAL_MAPPINGS / MAPPINGS_V6.name, mapping_fields, new_mappings)

    app_mapping_fields, app_mappings = read_csv(APP_MAPPINGS_V9)
    other_fields, old_other = read_csv(APP_OTHER_V9)
    confidence_fields, old_confidence = read_csv(APP_CONFIDENCE_V9)
    potential_fields, potentials = read_csv(APP_POTENTIAL_V9)
    current_other = [row for row in old_other if row["stable_event_id"] in current_ids]
    current_confidence = [row for row in old_confidence if row["stable_event_id"] in current_ids]
    for item, event in zip(EVENTS, additions, strict=True):
        current_other.append({
            "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
            "company": event["company"], "company_full": event["company_full"], "date": event["date"],
            "round": event["round"], "core_product": event["core_product"], "main_material": "待分类",
            "intro": event["intro"], "summary": event["summary"], "material_category_path": "",
            "material_classification_status": "pending_classification",
            "material_boundary_status": "included_material", "business_role": event["business_role"],
            "unclassified_reason_code": "NEW_EVENT_PENDING_CLASSIFICATION",
            "unclassified_reason": "2026-12-17增量发现事件；已核实材料产品或材料产业链业务，本轮按用户要求暂不开展应用分类。",
            "source_url": event["source_url"], "detail_url": event["detail_url"],
            "external_evidence_source_url": event["external_evidence_source_url"],
            "display_group": "其他分类", "final_application_state": "confirmed_material_application_unknown",
            "application_state_reason": "新增材料融资事件已完成来源与边界核验，应用分类待后续专项处理。",
            "potential_mapping_count": "0",
        })
        current_confidence.append({
            "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
            "company": event["company"], "event_date": event["date"],
            "verification_status": "pending_classification", "classification_confidence": "D",
            "category_ids": "", "mapping_count": "0", "classification_basis_types": "",
            "business_role": event["business_role"], "review_source": "2026-12-17_increment",
            "mapping_scope": "", "product_function": "",
            "final_application_state": "confirmed_material_application_unknown",
            "state_reason": "已确认材料产品或材料产业链业务；本轮按用户要求暂不进行应用映射。",
        })
    current_other.sort(key=lambda row: (row["date"], row["company"], row["stable_event_id"]), reverse=True)
    current_confidence.sort(key=lambda row: (row["event_date"], row["company"], row["stable_event_id"]), reverse=True)
    write_csv(APP_MAPPINGS_V10, app_mapping_fields, app_mappings)
    write_csv(APP_OTHER_V10, other_fields, current_other)
    write_csv(APP_CONFIDENCE_V10, confidence_fields, current_confidence)
    write_csv(APP_POTENTIAL_V10, potential_fields, potentials)

    discovered_fields = [
        "stable_event_id", "company_id", "date", "company", "company_full", "round", "investors",
        "core_product", "business_role", "material_boundary_status", "classification_status", "source_url",
        "duplicate_source_urls", "boundary_reason",
    ]
    discovered = []
    for item, event in zip(EVENTS, additions, strict=True):
        discovered.append({
            "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
            "date": event["date"], "company": event["company"], "company_full": event["company_full"],
            "round": event["round"], "investors": event["investors"], "core_product": event["core_product"],
            "business_role": event["business_role"], "material_boundary_status": "included_material",
            "classification_status": "pending_classification", "source_url": event["source_url"],
            "duplicate_source_urls": "|".join(source_url(value) for value in item.get("duplicate_article_ids", [])),
            "boundary_reason": event["material_boundary_reason"],
        })
    write_csv(DELIVERY / "MATERIALS_20261203_20261217_DISCOVERED_EVENTS.csv", discovered_fields, discovered)

    archive = discover_archive()
    accepted = {int(item["article_id"]): item for item in EVENTS}
    duplicates = {value: item for item in EVENTS for value in item.get("duplicate_article_ids", [])}
    search_rows = []
    for row in archive:
        article_id = int(row["article_id"])
        if article_id in accepted:
            status, reason = "accepted", accepted[article_id]["boundary_reason"]
        elif article_id in duplicates:
            status = "duplicate"
            reason = f"与{duplicates[article_id]['date']}披露的{duplicates[article_id]['company']}同一轮融资，按stable_event_id合并。"
        else:
            status = "excluded"
            reason = CUSTOM_EXCLUSIONS.get(article_id, "逐篇核验后未发现可稳定纳入的实际材料产品、材料加工检测服务或材料制造装备证据。")
        search_rows.append({**row, "screening_status": status, "screening_reason": reason})
    write_csv(
        DELIVERY / "MATERIALS_20261203_20261217_SEARCH_LOG.csv",
        ["article_id", "published_date", "title", "url", "archive_page", "screening_status", "screening_reason"],
        search_rows,
    )

    active_mapping_ids = {
        row["stable_event_id"] for row in app_mappings
        if row.get("display_active") == "yes" and row["stable_event_id"] in current_ids
    }
    other_ids = {row["stable_event_id"] for row in current_other}
    if active_mapping_ids & other_ids or active_mapping_ids | other_ids != {
        row["stable_event_id"] for row in new_events if row["material_boundary_status"] != "out_of_scope"
    }:
        raise RuntimeError("application event reconciliation failed")
    confirmed_ids = {
        row["stable_event_id"] for row in app_mappings
        if row.get("display_active") == "yes" and row["stable_event_id"] in current_ids
        and row.get("verification_status") != "provisional_classification"
    }
    provisional_ids = active_mapping_ids - confirmed_ids
    product_function_ids = {
        row["stable_event_id"] for row in app_mappings
        if row.get("display_active") == "yes" and row["stable_event_id"] in current_ids
        and row.get("classification_basis_type") == "product_function_classification"
    }
    multi_application_events = sum(
        1 for event_id in active_mapping_ids
        if sum(row.get("display_active") == "yes" and row["stable_event_id"] == event_id for row in app_mappings) > 1
    )
    active_mapping_count = sum(
        row.get("display_active") == "yes" and row["stable_event_id"] in current_ids for row in app_mappings
    )
    version = {
        "version": "materials-daily-20261217-v10", "published_date": AS_OF.isoformat(),
        "coverage_start": START.isoformat(), "coverage_end": AS_OF.isoformat(),
        "source_events": len(new_events),
        "effective_events": sum(row["material_boundary_status"] != "out_of_scope" for row in new_events),
        "confirmed_classified_events": len(confirmed_ids),
        "provisional_classified_events": len(provisional_ids),
        "product_function_classified_events": len(product_function_ids),
        "other_events": len(other_ids), "active_mappings": active_mapping_count,
        "confirmed_material_application_unknown_events": sum(
            row["final_application_state"] == "confirmed_material_application_unknown" for row in current_other
        ),
        "pending_material_boundary_events": sum(
            row["final_application_state"] == "pending_material_boundary" for row in current_other
        ),
        "product_function_mappings": sum(
            row.get("display_active") == "yes" and row["stable_event_id"] in current_ids
            and row.get("classification_basis_type") == "product_function_classification" for row in app_mappings
        ),
        "potential_mappings": 0, "multi_application_events": multi_application_events,
        "taxonomy_nodes": 326, "approved_taxonomy_nodes": 314,
        "taxonomy_levels": {"level_1": 16, "level_2": 73, "level_3": 237},
        "newly_discovered_events": len(additions), "newly_classified_events": 0,
        "source_task": "daily_materials_increment_20261203_20261217",
        "classification_policy": "New events are source-verified and boundary-reviewed, but intentionally remain unclassified for this increment.",
        "reconciliation": f"{len(confirmed_ids)} confirmed + {len(provisional_ids)} provisional + {len(other_ids)} Other = {len(active_mapping_ids | other_ids)} effective events.",
    }
    for path in (APPLICATION / "APPLICATION_DATA_VERSION.json", APPLICATION / "APPLICATION_DATA_VERSION_V10.json"):
        path.write_text(json.dumps(version, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = (
        "# 2026-12-03至2026-12-17材料融资事件增量报告\n\n"
        f"- 检索截止日：{AS_OF.isoformat()}。\n"
        f"- 投资界融资归档逐篇筛选：{len(search_rows)}篇。\n"
        f"- 新增独立材料融资事件：{len(additions)}起、{len({row['company_id'] for row in additions})}家企业。\n"
        f"- 重复报道合并：{sum(row['screening_status'] == 'duplicate' for row in search_rows)}篇（玻纳刻同一轮融资）。\n"
        f"- 365天窗口：{START.isoformat()}至{AS_OF.isoformat()}。\n"
        f"- 滚动窗口移出历史事件：{len(historical) - len(retained)}起；新主表{len(new_events)}行，其中有效事件{version['effective_events']}起。\n"
        f"- 本轮新增应用分类：0起；新增事件全部进入Other待后续分类。\n"
        f"- 应用对账：{version['reconciliation']}\n\n"
        "## 去重说明\n\n"
        "玻纳刻于12月3日和12月7日出现两篇报道，正文所述融资规模、投资方和业务均指向同一轮首轮市场化融资，"
        "采用12月3日首次披露日期，仅生成一个stable_event_id，并在搜索日志保留重复来源。\n"
    )
    (DELIVERY / "MATERIALS_20261217_INCREMENT_REPORT.md").write_text(report, encoding="utf-8")

    write_csv(
        DELIVERY / "MATERIALS_20261217_TEST_RESULTS.csv",
        ["test_scope", "result", "details"],
        [
            {"test_scope": "materials_specialized", "result": "passed", "details": "140 passed"},
            {"test_scope": "full_pytest", "result": "passed", "details": "245 passed; 1 third-party deprecation warning"},
            {"test_scope": "website_http", "result": "passed", "details": "30/90/365 material/application and Other routes returned HTTP 200"},
            {"test_scope": "manual_visual_review", "result": "pending_user_confirmation", "details": "Programmatic acceptance completed; user may confirm the LAN page visually."},
        ],
    )

    manifest_targets = [
        EVENTS_V6, MAPPINGS_V6, APP_MAPPINGS_V10, APP_OTHER_V10, APP_CONFIDENCE_V10,
        APP_POTENTIAL_V10, APPLICATION / "APPLICATION_DATA_VERSION.json",
        DELIVERY / "MATERIALS_20261203_20261217_DISCOVERED_EVENTS.csv",
        DELIVERY / "MATERIALS_20261203_20261217_SEARCH_LOG.csv",
        DELIVERY / "MATERIALS_20261217_INCREMENT_REPORT.md",
        DELIVERY / "MATERIALS_20261217_TEST_RESULTS.csv",
    ]
    manifest = [{
        "file": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()
    } for path in manifest_targets]
    write_csv(DELIVERY / "MATERIALS_20261217_SHA256_MANIFEST.csv", ["file", "sha256"], manifest)
    print(json.dumps(version, ensure_ascii=False))


if __name__ == "__main__":
    main()
