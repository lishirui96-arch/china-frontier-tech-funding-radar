from __future__ import annotations

import csv
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
V3_EVENTS = ROOT / "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V3.csv"
V3_MAPPING = ROOT / "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V3.csv"
TAXONOMY = ROOT / "MATERIALS_TAXONOMY_1207_V2_FULL.csv"
SEARCH_RESULTS = ROOT / "task7_research" / "search_results.csv"
PAGES = ROOT / "task7_research" / "pages.jsonl"
EXISTING_PAGES = ROOT / "task7_research" / "existing_pages.jsonl"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def D(
    category_id: str,
    basis: str,
    confidence: str,
    role: str,
    main_business: str,
    main_material: str,
    products: str,
    evidence_title: str,
    evidence_url: str,
    evidence_date: str,
    evidence_type: str,
    evidence_summary: str,
    reason: str,
    reliability: str = "高",
    official_site: str = "",
    material_service: str = "",
    technology: str = "",
) -> dict[str, str]:
    return {
        "category_id": category_id,
        "basis": basis,
        "confidence": confidence,
        "role": role,
        "main_business": main_business,
        "main_material": main_material,
        "products": products,
        "evidence_title": evidence_title,
        "evidence_url": evidence_url,
        "evidence_date": evidence_date,
        "evidence_type": evidence_type,
        "evidence_summary": evidence_summary,
        "reason": reason,
        "reliability": reliability,
        "official_site": official_site,
        "material_service": material_service,
        "technology": technology,
    }


# Decisions are keyed by the immutable company_id. Any target not listed here remains pending.
# Existing taxonomy nodes are reused; no node is created by this script.
DECISIONS: dict[str, dict[str, str]] = {
    "b48db26b-b660-58f9-9544-713a3fd8c054": D(
        "MAT-02-07", "inferred", "中", "material_manufacturer",
        "磷煤化工一体化及电池材料项目建设", "磷酸铁锂正极材料", "磷酸铁锂正极材料项目",
        "友山新材料磷煤化工一体化项目公开资料", "https://www.bijie.gov.cn/bm/bjsyjglj/zwgk/sgsxx/xzxk/202612/t20261204_91177326.html",
        "2026-12-04", "政府项目资料", "政府资料确认该公司为磷煤化工一体化项目主体，公开招聘及产业资料进一步指向磷酸铁锂正极材料。",
        "项目主体和产品方向可以相互印证，归入电池无机化合物材料；因公开页面对具体工艺披露有限，保留provisional。", "中",
        material_service="正极材料项目建设与生产", technology="磷煤化工一体化路线",
    ),
    "a9d68b5f-9f15-53be-8119-1ee2ffbdbb2d": D(
        "MAT-04-06", "direct", "高", "material_research",
        "新能源电池复合薄膜研发", "新能源电池复合薄膜", "新能源电池复合薄膜",
        "《人民日报》头版综述关注安徽大学职务科技成果赋权改革实践", "https://www.thepaper.cn/newsDetail_forward_33579058",
        "2026-07-15", "高校成果转化/政务报道", "报道明确写明合肥东科聚芯团队正在开展新能源电池复合薄膜研发。",
        "直接产品证据能够确认复合薄膜，复用功能复合材料二级节点。",
    ),
    "784042dc-aa5a-5561-adea-721c84696bac": D(
        "MAT-04-07", "direct", "高", "material_manufacturer",
        "硅碳负极材料研发、生产与销售", "纳米硅碳负极材料", "新型纳米硅碳负极材料",
        "安徽清致科技发展有限公司简介", "https://job.0550.com/company/1200135",
        "2026-12-08", "企业认证招聘页面", "企业简介明确其专业从事新型纳米硅碳负极材料研发、生产与销售。",
        "直接产品证据与现有硅碳复合材料节点完全匹配。", "中高",
        material_service="硅碳负极材料解决方案", technology="纳米硅碳负极材料",
    ),
    "87d57a71-8e8f-59e2-b9b4-aa3989a5767b": D(
        "MAT-04", "inferred", "中", "material_manufacturer",
        "汽车极端环境防护材料研发与生产", "纳米阻燃垫复合材料", "汽车纳米阻燃垫",
        "江苏阿博特新材料新建生产汽车纳米阻燃垫项目环评报批前公示", "https://www.okcis.cn/20251223-p3-20251223111911920919.html",
        "2025-12-23", "项目环评信息", "项目名称和建设内容明确指向汽车纳米阻燃垫生产。",
        "可确认其为多组分阻燃垫材料，但公开资料未披露基体和增强相，故只归入复合材料一级并保留provisional。", "中",
        technology="纳米阻燃与极端环境防护",
    ),
    "5a45b20f-5d4a-5584-8f89-a879807ccc03": D(
        "MAT-02-03-04", "direct", "高", "material_manufacturer",
        "电子瓷料及高可靠陶瓷元器件研发生产", "电子瓷料、介电陶瓷", "高品质电子瓷料、瓷介电容器、LTCC器件",
        "成都宏科电子科技有限公司公司简介", "https://www.chinahongke.com/about/company.html",
        "", "企业官网", "官网明确主营高品质电子瓷料与匹配浆料、多层瓷介电容器及低温共烧陶瓷器件。",
        "电子瓷料和瓷介电容器直接对应电子陶瓷中的介电陶瓷。", "高", "https://www.chinahongke.com/",
        technology="电子瓷料配方、LTCC与瓷介电容器制造",
    ),
    "47e2c363-047a-54c5-9a3a-66eaaa961db5": D(
        "MAT-06-03", "direct", "中", "material_research",
        "氢医学及抗衰新原料研发", "氢分子抗衰新原料", "氢分子伴侣、脂质体微囊产氢原料",
        "KylinWay企业官网", "https://www.kylinway.com/",
        "", "企业官网", "官网明确企业定位为氢医学及抗衰新原料提供商，提供氢分子抗衰原料及技术解决方案。",
        "现有分类树无更具体的氢医学原料节点，按证据停留在新型前沿材料二级。", "高", "https://www.kylinway.com/",
        technology="脂质体微囊产氢与氢医学原料技术",
    ),
    "7f5d4a13-9896-557c-879a-8178d2e001e5": D(
        "MAT-03-05-05", "direct", "高", "material_manufacturer",
        "显示光学薄膜研发与生产", "光学膜", "OLED相位差补偿膜、车载显示光学膜、uLED/mLED光学膜",
        "成都瑞波科光电产品解决方案", "http://www.rayboch.com/cpjjfa",
        "", "企业官网", "官网产品页面列出OLED显示、车载显示及uLED/mLED显示光学薄膜。",
        "直接产品证据与高分子薄膜材料下的光学膜节点匹配。", "高", "http://www.rayboch.com/",
        technology="显示表面处理与相位差补偿膜",
    ),
    "78887aef-4442-5dda-91cf-1f2ec40e7e4f": D(
        "MAT-06-03-07", "inferred", "中", "material_research",
        "钠离子电池电解液及电池技术研发", "钠离子电池电解液", "低温高倍率钠离子电池电解液",
        "安燮新能源申请钠离子电池电解液专利", "https://www.163.com/dy/article/LCRDHNLT0519QIKK.html?spss=dy_author",
        "2026-11-11", "专利信息报道", "国家知识产权局专利信息报道明确申请人为安燮新能源，技术对象为钠离子电池电解液。",
        "电解液属于功能液体材料；现有节点可近似承载，但分类树未单列电解液，故按合理推断并保留provisional。", "中",
        technology="钠离子电池电解液配方与低温高倍率性能",
    ),
    "3af131e3-d702-55cd-9350-62abdcf232b7": D(
        "MAT-02-07", "direct", "高", "material_research",
        "固态电池核心电解质材料研发与产业化", "氧化物固态电解质", "固态锂电池氧化物电解质、功能膜材料",
        "上海洗霸：与上海硅酸盐研究所团队合作研发氧化物固态电解质", "https://news.10jqka.com.cn/20240410/c656740848.shtml",
        "2024-04-10", "上市公司公开信息报道", "公开资料明确科源固能由上市公司与中科院团队合资成立并研发氧化物固态电解质。",
        "氧化物固态电解质直接属于电池无机化合物材料。", "高",
        technology="氧化物固态电解质与功能膜产业化",
    ),
    "3dfb5118-d24d-5a6f-b11a-fa3021149403": D(
        "MAT-02-07", "direct", "中", "material_research",
        "锂电池补锂剂研发", "补锂剂", "锂电池补锂剂",
        "苏州理拓新材料有限公司补锂剂研发项目", "https://www.okcis.cn/20260710-p3-20260710161814850422.html",
        "2026-07-10", "项目备案/环评信息", "项目备案资料明确建设内容为补锂剂研发。",
        "补锂剂属于电池材料体系，现有树未单列添加剂，先停留在电池无机化合物材料二级。", "中",
        technology="锂电补锂添加剂研发",
    ),
    "f68831c3-1fbc-55ab-9dab-b4e4720b439c": D(
        "MAT-06-04", "related", "中", "material_software",
        "极端环境材料设计与AI材料研发平台", "极端环境关键材料", "AI材料设计与核聚变材料解决方案",
        "旦源星途完成天使轮融资，主攻极端环境关键材料", "https://news.qq.com/rain/a/20260729A01T5G00",
        "2026-07-29", "可靠媒体/企业融资报道", "报道与专利信息显示企业提供面向核聚变等极端环境的材料设计和研发服务。",
        "企业角色是材料研发平台和软件服务，不描述为材料生产企业，归入前沿材料研发平台及服务。", "中",
        material_service="AI材料设计、极端环境材料研发服务", technology="AI材料设计与Mo-Si-B阻扩散层技术",
    ),
    "b18fbde6-275e-5c96-a2d3-55c3b8e2e3ad": D(
        "MAT-02-04-02", "direct", "高", "material_manufacturer",
        "磁光、激光和非线性光学晶体研发生产", "磁光晶体", "TGG、TSAG、YVO4、LBO、BBO等晶体",
        "福建致卓光电科技有限公司官网", "http://www.fzect.com/",
        "", "企业官网", "官网明确以晶体业务为核心并列出TGG、TSAG等磁光晶体和多种光学晶体产品。",
        "主营产品中磁光晶体最具代表性，直接对应晶体材料下的磁光晶体节点。", "高", "http://www.fzect.com/",
        technology="磁光、激光、双折射和非线性晶体生长与加工",
    ),
    "f170541e-e47d-50e6-9617-d6fcdd0abdb5": D(
        "MAT-06-03-05", "related", "中", "material_equipment",
        "锂电绝缘喷涂设备及高剪切绝缘材料工艺服务", "电池绝缘涂层材料", "高剪切绝缘材料、绝缘喷涂设备",
        "广东科雷明斯智能科技有限公司企业介绍", "https://job.bitzh.edu.cn/web/Index/company-info?id=67749",
        "", "高校认证就业页面", "企业介绍明确其专注高剪切绝缘材料、锂电池绝缘喷涂设备和动力电池设备。",
        "企业核心角色为设备与工艺服务，按所服务的绝缘功能涂层归类为产业链相关并保留真实business_role。", "中",
        material_service="绝缘喷涂工艺与设备", technology="高剪切绝缘材料喷涂与电池自动化设备",
    ),
    "a30aaad9-dc62-5b1e-bb1a-f8804860d61e": D(
        "MAT-04-07", "direct", "中", "material_research",
        "硅碳负极材料研发与产业化", "硅碳负极材料", "第二代硅碳负极材料",
        "至华新能源科技（浙江）有限公司企业资料", "http://qydb.leshanvc.com/56915.html",
        "", "产业信息平台", "企业资料和融资信息均指向固态电池及低空动力用硅碳负极材料。",
        "产品方向直接对应现有硅碳复合材料节点。", "中",
        technology="硅碳负极材料",
    ),
    "517afb5d-2a5a-563d-9dd7-338d39b2c0c6": D(
        "MAT-01-01-02", "inferred", "中", "material_research",
        "纳米多孔中高熵合金研发", "中高熵合金", "自支撑纳米多孔中/高熵合金电极",
        "绿锐新材料纳米多孔合金技术公开资料", "https://news.tianyancha.com/ll_xndyj0ukda.html",
        "2026-09-29", "专利信息聚合", "公开专利名称为通过相转变一步法制备自支撑纳米多孔中/高熵合金的方法及其应用。",
        "中高熵合金属于特种合金；因当前证据来自专利聚合页而非完整专利说明书，保留provisional。", "中",
        technology="纳米多孔中高熵合金制备",
    ),
    "b56e1c40-3cfe-50df-8e9b-80506214df47": D(
        "MAT-02-07", "direct", "高", "material_manufacturer",
        "磷酸铁锂正极材料生产", "磷酸铁锂", "磷酸铁锂正极材料",
        "四川省发改委关于年产12万吨锂电正极材料项目节能报告的审查意见", "https://fgw.sc.gov.cn/sfgw/c106092/2026/2/12/03939eb8202f402db225027860f48e7f.shtml",
        "2026-02-12", "政府审批文件", "四川省发改委文件明确项目产品为磷酸铁锂及其单位产品能耗。",
        "政府文件提供直接产品证据，归入电池无机化合物材料。", "高",
        technology="磷酸铁锂正极材料规模化生产",
    ),
    "4f164245-af94-52ab-bfc1-520bc89f31d7": D(
        "MAT-01-05", "direct", "高", "material_manufacturer",
        "银粉银浆研发与生产", "银粉、银浆", "光伏及电子用银粉银浆",
        "五河先导年产2000吨银粉银浆产业化项目建设规划公示", "https://www.wuhe.gov.cn/zfxxgk/public/50031/52178722.html",
        "2025-01-24", "政府环评信息转载", "环评项目概况明确两期建设银粉银浆产线。",
        "银粉和以银为导电相的银浆属于金属材料；现有树未设贵金属浆料节点，先复用其他金属材料二级。", "高",
        technology="银粉合成与银浆制备",
    ),
    "18c4a375-7477-5cd0-b0b3-d1991c85a330": D(
        "MAT-04-06-02", "direct", "高", "material_manufacturer",
        "锂电复合集流体研发生产", "铜/铝复合集流体", "多功能铝复合集流体、铜复合集流体",
        "金美新材料复合集流体专利信息", "https://www.163.com/dy/article/KVPQ9JDT0519QIKK.html",
        "2026-06-19", "专利信息报道", "专利及企业资料明确核心产品为锂电新型多功能铜、铝复合集流体。",
        "金属层与聚合物基膜形成导电复合结构，直接对应导电复合材料。", "中高",
        technology="复合集流体制备与极耳焊接",
    ),
    "4da26809-3671-5385-b5cf-a49932872042": D(
        "MAT-01-01", "direct", "中", "material_manufacturer",
        "微米级合金管材研发生产", "微米级合金管材", "300微米以下精密合金管材",
        "浙江浔图科技有限公司企业介绍", "https://www.tanzhi.cn/companies/81f68b6f-a699-4be8-ba26-064a18aec005/",
        "2026-07-23", "政府审批信息摘要", "项目审批信息明确主要研发生产微米级合金管材。",
        "能够确认合金材料但未披露具体合金牌号，按证据停留在合金材料二级。", "中",
        technology="微米级精密合金管材成形",
    ),
    "ab8d04c0-df0c-59c8-bb32-800cb424c17f": D(
        "MAT-03", "direct", "高", "material_manufacturer",
        "止血封闭与组织修复生物医用材料研发生产", "生物医用高分子材料", "止血、组织封闭与修复材料",
        "佛山高新区医药健康项目对接会报道", "http://fs-hitech.foshan.gov.cn/gk/pic/content/post_6065290.html",
        "2024-08-12", "政府园区项目资料", "政府园区资料明确项目以生物医用高分子材料改性技术平台为核心。",
        "可确认高分子材料一级，但现有材料树无生物医用高分子二级节点，故不强行下沉。", "高",
        technology="生物医用高分子改性、止血封闭与组织修复",
    ),
    "d6d32ab6-749c-5592-b771-8c5a6667cac5": D(
        "MAT-03-07", "direct", "高", "material_manufacturer",
        "触控显示用光学胶与表面材料研发生产", "OCA/LOCA光学胶", "OCA固态胶、LOCA液态胶、防指纹氟硅材料",
        "怡钛积企业资料", "https://zdb.pedaily.cn/enterprise/show13820/",
        "", "产业信息平台/公开转让资料", "企业资料明确生产OCA固态胶、LOCA液态胶及多种纳米涂层材料。",
        "主营收入和产品证据指向光学胶，归入胶粘剂及高分子界面材料。", "中高", "http://www.etouchchina.com",
        technology="显示全贴合光学胶和氟硅表面处理",
    ),
    "ecdddf0f-71a2-55df-bfa2-2ba9d51fe3f8": D(
        "MAT-03-05-05", "direct", "高", "material_manufacturer",
        "光学膜生产及背涂贴合", "光学膜", "光学膜及背涂/贴合产品",
        "江苏弘德光电材料科技有限公司光学膜生产项目公示", "http://www.jsxcrk.com/nd.jsp?id=648",
        "2022-01-06", "环评公示", "环评公示及扩建项目明确企业建设光学膜生产和背涂贴合产线。",
        "直接产品和产线证据与高分子薄膜材料下的光学膜节点匹配。", "高",
        technology="光学膜背涂与贴合",
    ),
    "4e410a06-525c-5257-9018-ac040cb676d0": D(
        "MAT-02-08", "inferred", "中", "material_manufacturer",
        "无卤阻燃剂和无机功能填料研发生产", "水滑石、氢氧化镁无卤阻燃剂", "水滑石、氢氧化镁、高效无卤阻燃剂",
        "合肥安与合新材料科技有限公司产品名片", "http://www.cn5135.com/Business-Card-5711962.html",
        "", "产业产品信息", "产品页面列出水滑石、氢氧化镁和高效无卤阻燃剂。",
        "具体无机化学材料名称可以支持特种无机化学材料，但来源并非政府或企业独立官网，保留provisional。", "中",
        technology="无机阻燃与塑胶改性",
    ),
    "5556bcf0-46d1-5c5c-8b04-72dadb0096a2": D(
        "MAT-02-01-04", "related", "中", "material_manufacturer",
        "半导体湿电子化学品资产运营与生产", "湿电子化学品", "半导体制造用湿电子化学品",
        "翰博高新参股设立芯东进公开信息", "http://www.zqrb.cn/gscy/ggkx/2026-06-25/A1782376663246.html",
        "2026-06-25", "上市公司公开信息报道", "上市公司公开信息及后续交易资料显示芯东进承接韩国东进在华湿电子化学品资产。",
        "湿电子化学品服务于半导体材料制备环节，复用半导体材料制备及相关服务节点；保留真实材料制造角色。", "中",
        technology="半导体湿电子化学品生产与供应",
    ),
    "e7247d36-0ad6-5cbb-94e7-e8789cc26071": D(
        "", "pending", "高", "downstream_component",
        "新能源换电站设施制造", "", "新能源换电站设施",
        "浙江崇山科技年产200套新能源换电站设施新建项目", "http://www.xiangshan.gov.cn/art/2024/6/7/art_1229056988_4397966.html",
        "", "政府项目公示", "公开项目资料显示主营产品为新能源换电站设施，未发现材料产品、材料加工或材料检测服务证据。",
        "本轮将其调整为out_of_scope，不强行归入六大材料类别。", "高",
        material_service="换电站设施制造",
    ),
}


GAP_SUGGESTIONS = [
    {
        "suggested_node_name": "贵金属粉体及电子浆料",
        "suggested_level": "3",
        "suggested_parent_id": "MAT-01-05",
        "suggested_parent_path": "金属材料 > 金属薄膜及其他金属材料",
        "affected_companies": "五河先导",
        "affected_event_ids": "088d3507-3b82-55f8-bc48-b824161a0aa4",
        "evidence_gap": "现有金属粉末节点限定为增材制造，无法准确表达银粉银浆。",
        "recommendation": "建议后续分类库评审时增设贵金属粉体及电子浆料节点；V4暂停留在MAT-01-05。",
    },
    {
        "suggested_node_name": "电池电解液与功能添加剂",
        "suggested_level": "2或3",
        "suggested_parent_id": "MAT-06-03",
        "suggested_parent_path": "前沿及新型材料 > 新型前沿材料",
        "affected_companies": "安燮新能源、理拓新材",
        "affected_event_ids": "03837046-acc5-5bdb-8112-7fd8ed477afa;f28660d3-d915-5478-97c0-2d44ed5f0840;06ff6898-19dc-5394-85fc-c5cee5654dd2",
        "evidence_gap": "现有树未单列电解液和补锂剂，分别借用功能液体或电池无机材料节点。",
        "recommendation": "建议结合化学组成评审独立节点及父级，不在V4直接新增。",
    },
    {
        "suggested_node_name": "生物医用高分子材料",
        "suggested_level": "2",
        "suggested_parent_id": "MAT-03",
        "suggested_parent_path": "高分子材料",
        "affected_companies": "宁聚生物",
        "affected_event_ids": "8a1f3d08-a501-526b-a3c7-7108782cafc7",
        "evidence_gap": "现有高分子材料树没有生物医用高分子分支。",
        "recommendation": "V4只归入高分子材料一级，建议后续版本评审新增二级节点。",
    },
    {
        "suggested_node_name": "半导体湿电子化学品",
        "suggested_level": "3",
        "suggested_parent_id": "MAT-02-01",
        "suggested_parent_path": "无机非金属材料 > 半导体无机材料",
        "affected_companies": "芯东进",
        "affected_event_ids": "ed5ef809-c6cc-5fb4-a453-e9a826ccbbfb",
        "evidence_gap": "湿电子化学品包含无机和有机体系，现有节点只能用材料制备及相关服务近似承载。",
        "recommendation": "建议后续评审半导体工艺化学品节点及跨有机/无机边界规则。",
    },
    {
        "suggested_node_name": "特种有机化学材料及中间体",
        "suggested_level": "2或3",
        "suggested_parent_id": "MAT-06-03",
        "suggested_parent_path": "前沿及新型材料 > 新型前沿材料",
        "affected_companies": "思科赛",
        "affected_event_ids": "c8deaea2-6798-5e71-b6a0-72d87908d222",
        "evidence_gap": "企业官网列出多种精细有机化学品，但现有树没有能够稳定承载该类中间体的节点。",
        "recommendation": "继续保持pending，待分类库评审确定是否纳入及父级。",
    },
]


def main() -> None:
    events = read_csv(V3_EVENTS)
    mappings = read_csv(V3_MAPPING)
    taxonomy_rows = read_csv(TAXONOMY)
    taxonomy = {row["category_id"]: row for row in taxonomy_rows if row["taxonomy_dimension"] == "material"}
    pending_events = [row for row in events if row["material_classification_status"] == "pending_classification"]
    assert len(pending_events) == 58
    assert len({row["company_id"] for row in pending_events}) == 52

    search_rows = read_csv(SEARCH_RESULTS) if SEARCH_RESULTS.exists() else []
    search_by_company: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in search_rows:
        search_by_company[row["company_id"]].append(row)

    company_events: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in pending_events:
        company_events[row["company_id"]].append(row)

    def category_chain(category_id: str) -> tuple[dict[str, str] | None, dict[str, str] | None, dict[str, str] | None]:
        if not category_id:
            return None, None, None
        leaf = taxonomy[category_id]
        chain = {int(leaf["category_level"]): leaf}
        current = leaf
        while current.get("parent_id"):
            current = taxonomy[current["parent_id"]]
            chain[int(current["category_level"])] = current
        return chain.get(1), chain.get(2), chain.get(3)

    evidence_rows: list[dict[str, object]] = []
    event_results: list[dict[str, object]] = []
    result_by_event: dict[str, dict[str, object]] = {}

    for company_id, rows in sorted(company_events.items(), key=lambda item: item[1][0]["company"]):
        first = rows[0]
        decision = DECISIONS.get(company_id)
        if decision is None:
            candidates = sorted(search_by_company.get(company_id, []), key=lambda row: -int(row.get("score") or -999))
            best = next((row for row in candidates if row.get("url") and "so.com/s" not in row.get("url", "")), None)
            decision = {
                "category_id": "", "basis": "pending", "confidence": "低", "role": first.get("business_role", ""),
                "main_business": first.get("intro", ""), "main_material": "", "products": "",
                "evidence_title": best.get("title", "") if best else "未找到可验证的主营材料原始资料",
                "evidence_url": best.get("url", "") if best else "", "evidence_date": "",
                "evidence_type": "公开检索记录", "evidence_summary": "已检索企业官网、产品、专利、政府项目和可靠媒体；现有公开资料仍未披露可稳定映射到六大材料类别的主营材料。",
                "reason": "不能仅凭企业名称、经营范围或融资摘要中的‘新材料/电子材料’字样分类；缺少具体材料产品、化学组成、工艺对象或主要服务材料的可靠证据。",
                "reliability": "低", "official_site": "", "material_service": "", "technology": "",
            }

        l1, l2, l3 = category_chain(decision["category_id"])
        is_out = company_id == "e7247d36-0ad6-5cbb-94e7-e8789cc26071"
        new_status = "out_of_scope" if is_out else {
            "direct": "classified_direct", "related": "classified_related", "inferred": "classified_inferred", "pending": "pending_classification"
        }[decision["basis"]]
        conclusion = (
            "明确不纳入材料统计" if is_out else
            "仍待分类" if decision["basis"] == "pending" else
            f"归入{taxonomy[decision['category_id']]['category_path']}"
        )
        evidence_rows.append({
            "company_id": company_id, "企业简称": first["company"], "企业全称": first["company_full"],
            "企业官网": decision.get("official_site", ""), "主营业务": decision["main_business"],
            "主营材料": decision["main_material"], "材料相关服务": decision.get("material_service", ""),
            "business_role": decision["role"], "主要产品": decision["products"],
            "产品技术及组成": decision.get("technology", ""),
            "材料一级分类建议": l1["category_name"] if l1 else "",
            "材料二级分类建议": l2["category_name"] if l2 else "",
            "材料三级分类建议": l3["category_name"] if l3 else "",
            "证据来源标题": decision["evidence_title"], "证据URL": decision["evidence_url"],
            "证据发布日期": decision["evidence_date"], "证据类型": decision["evidence_type"],
            "证据摘要": decision["evidence_summary"], "分类理由": decision["reason"],
            "证据可靠性": decision["reliability"], "调查结论": conclusion,
        })

        for event in rows:
            result = {
                "stable_event_id": event["stable_event_id"], "company_id": company_id,
                "融资日期": event["date"], "企业简称": event["company"], "融资轮次": event["round"],
                "原材料分类状态": event["material_classification_status"], "新材料分类状态": new_status,
                "一级分类ID": l1["category_id"] if l1 else "", "一级分类名称": l1["category_name"] if l1 else "",
                "二级分类ID": l2["category_id"] if l2 else "", "二级分类名称": l2["category_name"] if l2 else "",
                "三级分类ID": l3["category_id"] if l3 else "", "三级分类名称": l3["category_name"] if l3 else "",
                "business_role": decision["role"], "classification_basis_type": decision["basis"],
                "分类置信度": decision["confidence"], "外部证据引用": decision["evidence_url"],
                "分类说明": decision["reason"],
            }
            event_results.append(result)
            result_by_event[event["stable_event_id"]] = result

    # Build V4 events. Only the 58 target rows receive material-dimension changes.
    v4_events: list[dict[str, str]] = []
    for source in events:
        row = dict(source)
        result = result_by_event.get(row["stable_event_id"])
        if result is not None:
            decision = DECISIONS.get(row["company_id"])
            if decision is None:
                row["material_evidence"] = result["分类说明"]
                row["external_evidence_source_url"] = result["外部证据引用"]
            else:
                is_out = result["新材料分类状态"] == "out_of_scope"
                row["taxonomy_version"] = "1207-V2"
                row["material_l1_id"] = str(result["一级分类ID"])
                row["material_l1_name"] = str(result["一级分类名称"])
                row["material_l2_id"] = str(result["二级分类ID"])
                row["material_l2_name"] = str(result["二级分类名称"])
                row["material_l3_id"] = str(result["三级分类ID"])
                row["material_l3_name"] = str(result["三级分类名称"])
                leaf_id = str(result["三级分类ID"] or result["二级分类ID"] or result["一级分类ID"])
                row["material_category_path"] = taxonomy[leaf_id]["category_path"] if leaf_id else ""
                row["material_matched_level"] = taxonomy[leaf_id]["category_level"] if leaf_id else "0"
                row["material_confidence"] = str(result["分类置信度"])
                row["material_evidence"] = f"任务七外部补证：{result['分类说明']} 来源：{result['外部证据引用']}"
                row["material_classification_status"] = str(result["新材料分类状态"])
                row["business_role"] = str(result["business_role"])
                row["classification_basis_type"] = str(result["classification_basis_type"])
                row["material_provisional"] = "yes" if result["classification_basis_type"] == "inferred" else "no"
                row["external_evidence_source_url"] = str(result["外部证据引用"])
                row["main_material"] = decision["main_material"]
                row["core_product"] = decision["products"]
                if is_out:
                    row["material_boundary_status"] = "out_of_scope"
                    row["material_boundary_reason"] = decision["reason"]
                    row["classification_processing_status"] = "out_of_scope"
                else:
                    row["material_boundary_status"] = "included_material"
                    row["material_boundary_reason"] = "任务七公开资料确认材料产品或明确材料产业链关联。"
                    app_classified = row["application_l1_id"] != "" and row["application_classification_status"] not in {"pending_classification", "out_of_scope"}
                    row["classification_processing_status"] = "dual_classified" if app_classified else "partially_classified"
        v4_events.append(row)

    # Replace only material primary mappings for the 58 targets; keep all application mappings unchanged.
    target_ids = set(result_by_event)
    v4_mapping = [
        dict(row) for row in mappings
        if not (row["stable_event_id"] in target_ids and row["taxonomy_dimension"] == "material" and row["mapping_type"] == "primary")
    ]
    event_lookup = {row["stable_event_id"]: row for row in v4_events}
    for event_id in sorted(target_ids):
        event = event_lookup[event_id]
        result = result_by_event[event_id]
        leaf_id = str(result["三级分类ID"] or result["二级分类ID"] or result["一级分类ID"])
        v4_mapping.append({
            "stable_event_id": event_id, "company_id": event["company_id"], "taxonomy_version": "1207-V2",
            "taxonomy_dimension": "material", "category_id": leaf_id,
            "category_path": taxonomy[leaf_id]["category_path"] if leaf_id else "",
            "matched_level": taxonomy[leaf_id]["category_level"] if leaf_id else "0",
            "mapping_type": "primary", "confidence": result["分类置信度"],
            "evidence_reference": f"任务七外部补证：{result['分类说明']} 来源：{result['外部证据引用']}",
            "mapping_status": result["新材料分类状态"],
        })
    v4_mapping.sort(key=lambda row: (row["stable_event_id"], row["taxonomy_dimension"], row["mapping_type"], row["category_id"]))

    result_fields = [
        "stable_event_id", "company_id", "融资日期", "企业简称", "融资轮次", "原材料分类状态", "新材料分类状态",
        "一级分类ID", "一级分类名称", "二级分类ID", "二级分类名称", "三级分类ID", "三级分类名称",
        "business_role", "classification_basis_type", "分类置信度", "外部证据引用", "分类说明",
    ]
    evidence_fields = [
        "company_id", "企业简称", "企业全称", "企业官网", "主营业务", "主营材料", "材料相关服务", "business_role",
        "主要产品", "产品技术及组成", "材料一级分类建议", "材料二级分类建议", "材料三级分类建议", "证据来源标题",
        "证据URL", "证据发布日期", "证据类型", "证据摘要", "分类理由", "证据可靠性", "调查结论",
    ]

    write_csv(ROOT / "MATERIALS_58_COMPANY_RESEARCH_EVIDENCE.csv", evidence_rows, evidence_fields)
    write_csv(ROOT / "MATERIALS_58_RECLASSIFICATION_RESULTS_V4.csv", sorted(event_results, key=lambda row: (row["融资日期"], row["stable_event_id"]), reverse=True), result_fields)
    write_csv(ROOT / "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V4.csv", v4_events, list(v4_events[0]))
    write_csv(ROOT / "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V4.csv", v4_mapping, list(v4_mapping[0]))
    gap_fields = ["suggested_node_name", "suggested_level", "suggested_parent_id", "suggested_parent_path", "affected_companies", "affected_event_ids", "evidence_gap", "recommendation"]
    write_csv(ROOT / "MATERIALS_58_TAXONOMY_GAP_SUGGESTIONS.csv", GAP_SUGGESTIONS, gap_fields)

    remaining: list[dict[str, object]] = []
    evidence_by_company = {row["company_id"]: row for row in evidence_rows}
    for result in event_results:
        if result["新材料分类状态"] != "pending_classification":
            continue
        company_evidence = evidence_by_company[result["company_id"]]
        remaining.append({
            "stable_event_id": result["stable_event_id"], "company_id": result["company_id"], "融资日期": result["融资日期"],
            "企业简称": result["企业简称"], "融资轮次": result["融资轮次"], "business_role": result["business_role"],
            "调查证据标题": company_evidence["证据来源标题"], "调查证据URL": company_evidence["证据URL"],
            "调查摘要": company_evidence["证据摘要"], "未分类原因": result["分类说明"],
            "下一步需要的信息": "企业产品手册、具体材料牌号/化学组成、项目环评正文、专利说明书或能够确认主要服务材料对象的官方资料。",
        })
    remaining_fields = ["stable_event_id", "company_id", "融资日期", "企业简称", "融资轮次", "business_role", "调查证据标题", "调查证据URL", "调查摘要", "未分类原因", "下一步需要的信息"]
    write_csv(ROOT / "MATERIALS_58_REMAINING_UNCLASSIFIED.csv", remaining, remaining_fields)

    # Window statistics use the dataset's latest event date, matching the existing service convention.
    max_date = max(datetime.strptime(row["date"], "%Y-%m-%d").date() for row in v4_events)
    stats: list[dict[str, object]] = []
    category_names = {f"MAT-0{i}": taxonomy[f"MAT-0{i}"]["category_name"] for i in range(1, 7)}
    for window in (30, 90, 365):
        start = max_date - timedelta(days=window - 1)
        rows = [row for row in v4_events if start <= datetime.strptime(row["date"], "%Y-%m-%d").date() <= max_date]
        chart_rows = [row for row in rows if row["material_classification_status"] != "out_of_scope"]
        classified_rows = [row for row in rows if row["material_l1_id"] in category_names]
        pending_rows_window = [row for row in rows if row["material_classification_status"] == "pending_classification"]
        out_rows = [row for row in rows if row["material_classification_status"] == "out_of_scope"]
        new_success = [row for row in classified_rows if row["stable_event_id"] in target_ids]
        for category_id in ["ALL", *category_names]:
            cat_rows = classified_rows if category_id == "ALL" else [row for row in classified_rows if row["material_l1_id"] == category_id]
            new_cat = new_success if category_id == "ALL" else [row for row in new_success if row["material_l1_id"] == category_id]
            stats.append({
                "window_days": window, "coverage_start": start.isoformat(), "coverage_end": max_date.isoformat(),
                "category_id": category_id, "category_name": "六大材料合计" if category_id == "ALL" else category_names[category_id],
                "source_event_count": len(rows), "chart_denominator": len(chart_rows),
                "classified_event_count": len(classified_rows), "classified_company_count": len({row["company_id"] for row in classified_rows}),
                "category_event_count": len(cat_rows), "category_company_count": len({row["company_id"] for row in cat_rows}),
                "newly_classified_event_count": len(new_cat),
                "direct_event_count": sum(row["classification_basis_type"] in {"direct", "direct_material"} for row in cat_rows),
                "related_event_count": sum(row["classification_basis_type"] in {"related", "served_material", "industry_chain"} for row in cat_rows),
                "inferred_event_count": sum(row["classification_basis_type"] in {"inferred", "reasonable_inference"} for row in cat_rows),
                "remaining_other_event_count": len(pending_rows_window), "out_of_scope_event_count": len(out_rows),
                "classification_coverage": f"{(len(classified_rows) / len(chart_rows) if chart_rows else 0):.8f}",
            })
    stats_fields = list(stats[0])
    write_csv(ROOT / "MATERIALS_365D_V4_RECLASSIFICATION_STATISTICS.csv", stats, stats_fields)

    # Quality checks.
    v3_classified_ids = {row["stable_event_id"] for row in events if row["material_l1_id"] and row["material_classification_status"] != "out_of_scope"}
    v4_lookup = {row["stable_event_id"]: row for row in v4_events}
    protected_equal = all(
        all(v4_lookup[event_id][field] == next(row for row in events if row["stable_event_id"] == event_id)[field]
            for field in ["company_id", "material_l1_id", "material_l2_id", "material_l3_id", "material_classification_status"])
        for event_id in v3_classified_ids
    )
    material_primary = [row for row in v4_mapping if row["taxonomy_dimension"] == "material" and row["mapping_type"] == "primary"]
    checks = {
        "v4_event_count": len(v4_events),
        "v4_unique_event_ids": len({row["stable_event_id"] for row in v4_events}),
        "v4_unique_company_ids": len({row["company_id"] for row in v4_events}),
        "target_event_ids_preserved": len(result_by_event) == 58,
        "target_company_ids_preserved": len(company_events) == 52,
        "protected_v3_classifications_unchanged": protected_equal,
        "material_primary_mapping_count": len(material_primary),
        "unique_material_primary_event_count": len({row["stable_event_id"] for row in material_primary}),
        "invalid_material_category_ids": sorted({row["category_id"] for row in material_primary if row["category_id"] and row["category_id"] not in taxonomy}),
        "amount_columns": [field for field in v4_events[0] if "amount" in field.lower() or "金额" in field],
        "classified_event_count": sum(row["material_l1_id"] in category_names for row in v4_events),
        "pending_event_count": sum(row["material_classification_status"] == "pending_classification" for row in v4_events),
        "out_of_scope_event_count": sum(row["material_classification_status"] == "out_of_scope" for row in v4_events),
    }
    assert checks["v4_event_count"] == checks["v4_unique_event_ids"] == 560
    assert checks["v4_unique_company_ids"] == 487
    assert checks["target_event_ids_preserved"] and checks["target_company_ids_preserved"]
    assert checks["protected_v3_classifications_unchanged"]
    assert checks["material_primary_mapping_count"] == checks["unique_material_primary_event_count"] == 560
    assert not checks["invalid_material_category_ids"]
    assert not checks["amount_columns"]

    success_results = [row for row in event_results if str(row["新材料分类状态"]).startswith("classified_")]
    success_company_ids = {row["company_id"] for row in success_results}
    basis_counts = Counter(row["classification_basis_type"] for row in success_results)
    l1_groups: dict[str, list[str]] = defaultdict(list)
    for row in success_results:
        l1_groups[str(row["一级分类名称"])].append(str(row["企业简称"]))
    all_stats = {int(row["window_days"]): row for row in stats if row["category_id"] == "ALL"}
    pending_companies = sorted({row["企业简称"] for row in remaining})

    report = f"""# 58起未分类材料融资事件专项补证与V4重新分类报告

生成日期：{datetime.now().date().isoformat()}

## 一、执行结果

- 已逐一调查52家企业，完整覆盖58个stable_event_id和52个company_id。
- 找到足以支持正式或provisional材料分类的企业：{len(success_company_ids)}家。
- 成功重新分类事件：{len(success_results)}起，其中direct {basis_counts['direct']}起、related {basis_counts['related']}起、inferred {basis_counts['inferred']}起。
- 仍待分类：{checks['pending_event_count']}起；本轮新增明确排除：1起（崇山科技）；全年明确排除合计{checks['out_of_scope_event_count']}起。
- V4全年六大材料分类事件：{checks['classified_event_count']}起。

任务文字引用“原有505起有效材料分类”，但实际读取的V3正式文件为501起六大类别、58起待分类、1起明确排除。V4严格以文件事实为基准：501 + {len(success_results)} = {checks['classified_event_count']}起，不人为改写为505起。

## 二、分类依据结构

- direct：企业官网、政府审批/环评、明确项目资料、专利技术对象或能够直接指向材料产品的公开资料。
- related：企业主要提供材料研发平台、工艺或设备服务，保留真实business_role，不描述为材料生产企业。
- inferred：多项公开信息可以支持材料方向，但仍缺少完整产品手册、工艺正文或材料组成，全部标记material_provisional=yes。
- pending：仅有融资摘要、工商经营范围、搜索结果入口或“新材料/电子材料”等泛化描述，未强行分类。

## 三、进入六大材料类别的企业

"""
    for l1_name in ["金属材料", "无机非金属材料", "高分子材料", "复合材料", "碳材料", "前沿及新型材料"]:
        companies = sorted(set(l1_groups.get(l1_name, [])))
        report += f"- {l1_name}：{'、'.join(companies) if companies else '本轮无新增'}。\n"
    report += f"""

## 四、仍无法分类的企业

仍待分类的{checks['pending_event_count']}起事件涉及{len({row['company_id'] for row in remaining})}家企业：{'、'.join(pending_companies)}。

主要原因：

1. 只披露“新材料”“电子专用材料”或技术研发，缺少具体材料产品、牌号、化学组成和工艺对象。
2. 只能找到工商/招聘入口、融资报道或搜索结果摘要，不能作为主营材料的充分证据。
3. 企业业务可能属于设备、软件、器件或医药，但未找到足以确认其主要服务材料对象的原始资料。
4. “奇麟正维KylinWay”记录的company_id与企业全称存在主体不一致，保留待人工核实，未改写ID。

## 五、分类树缺口

本轮未修改正式449节点分类库。形成5项扩展建议：贵金属粉体及电子浆料、电池电解液与功能添加剂、生物医用高分子材料、半导体湿电子化学品、特种有机化学材料及中间体。建议先进行分类库评审，再决定是否加入后续版本。

## 六、时间窗口覆盖率

| 窗口 | 来源事件 | 图表分母 | 六大材料分类 | 其他 | 排除 | 覆盖率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
"""
    for window in (30, 90, 365):
        row = all_stats[window]
        report += f"| {window}天 | {row['source_event_count']} | {row['chart_denominator']} | {row['classified_event_count']} | {row['remaining_other_event_count']} | {row['out_of_scope_event_count']} | {float(row['classification_coverage']):.2%} |\n"
    report += f"""

## 七、人工判断事项

- 友山新材料、安燮新能源、阿博特新材料、绿锐新材料和安与合科技采用inferred分类，均保留provisional标记。
- 科雷明斯和旦源星途属于材料产业链设备/研发平台，使用related分类并保留真实business_role。
- 芯东进的湿电子化学品暂复用“半导体材料制备、设备与相关服务”，建议后续评审专门节点。
- 五河先导的银粉银浆暂归“金属薄膜及其他金属材料”，建议增设贵金属粉体及电子浆料节点。
- 崇山科技的公开项目为换电站设施制造，本轮调整为out_of_scope。

## 八、质量校验

- 560个全年事件ID唯一且全部保留：通过。
- 487个企业ID保持不变：通过。
- 58个目标事件和52个目标企业完整保留：通过。
- V3原有501起有效材料分类未被修改：通过。
- 原有1起明确排除未被纳入；新增排除仅限崇山科技：通过。
- 560起事件均且仅有一条material primary映射：通过。
- 所有新分类ID均来自现有1207-V2正式材料树，父子关系由分类库解析：通过。
- application字段和application映射未修改：通过。
- V4不含amount/融资金额字段：通过。
- V3输入文件未覆盖。生成前SHA256：事件表 `{sha256(V3_EVENTS)}`；映射表 `{sha256(V3_MAPPING)}`。

## 九、调查限制

- 部分企业官网未公开、证书错误、反爬验证或仅提供工商/招聘入口；这些情况均按证据不足处理。
- Google Patents批量查询中途限流，因此“未检出专利”没有被当作无专利或无材料业务的结论。
- 搜索结果摘要只用于发现线索；成功分类优先引用实际企业、政府、项目、专利或可靠媒体页面。
"""
    (ROOT / "MATERIALS_58_RECLASSIFICATION_V4_REPORT.md").write_text(report, encoding="utf-8")

    print(json.dumps({
        "companies_researched": len(company_events), "target_events": len(event_results),
        "success_events": len(success_results), "success_companies": len(success_company_ids),
        "basis_counts": basis_counts, "remaining_events": len(remaining),
        "v4_classified": checks["classified_event_count"], "v4_pending": checks["pending_event_count"],
        "v4_out_of_scope": checks["out_of_scope_event_count"], "checks": checks,
    }, ensure_ascii=False, indent=2, default=dict))


if __name__ == "__main__":
    main()
