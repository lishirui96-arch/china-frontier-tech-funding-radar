from __future__ import annotations

import hashlib
import json
import uuid

from funding_radar.db import connect
from funding_radar.migrations import migrate
from funding_radar.repository import now, uid


NAMESPACE = uuid.UUID("e07fb64d-b3c0-50af-a5a9-40dbb56a6737")
BATCH_ID = str(uuid.uuid5(NAMESPACE, "2026-11-28_2026-12-02_increment"))


def source(article: int, day: str, title: str, excerpt: str) -> dict:
    month = day[:7].replace("-", "")
    return {"name": "投资界", "title": title,
            "url": f"https://news.pedaily.cn/{month}/{article}.shtml", "excerpt": excerpt}


def event(company: str, day: str, round_name: str, bucket: str, amount: str,
          investors: str, business: str, technology: str, evidence: dict,
          industry_code: str, *, suffix: str = "", status: str = "pending",
          currency: str | None = "CNY") -> dict:
    stable_id = str(uuid.uuid5(NAMESPACE, f"{company}|{day}|{round_name}|{suffix}"))
    return dict(stable_id=stable_id, company=company, day=day, round=round_name,
                bucket=bucket, amount=amount, currency=currency, investors=investors,
                business=business, technology=technology, source=evidence,
                industry_code=industry_code, status=status)


EVENTS: list[dict] = []


def add(article: int, day: str, title: str, excerpt: str, company: str,
        round_name: str, bucket: str, amount: str, investors: str, business: str,
        technology: str, industry_code: str, **kwargs) -> None:
    EVENTS.append(event(company, day, round_name, bucket, amount, investors, business,
                        technology, source(article, day, title, excerpt), industry_code, **kwargs))


add(572571, "2026-11-30", "奇算光启完成累计近10亿元融资", "奇算光启完成超5亿元新一轮融资，累计融资近10亿元。",
    "奇算光启", "轮次未披露", "pending", "超5亿元人民币", "头部科技战略投资方及头部VC（联合领投）",
    "光计算芯片与算力基础设施", "光计算芯片、光电互连与先进计算", "02", status="needs_verification")
add(572573, "2026-11-30", "仓潮科技获数千万融资", "仓潮科技完成数千万元天使++轮融资。",
    "仓潮科技", "天使++轮", "early", "数千万元人民币", "兴证资本、高华科技", "近岸具身智能机器人",
    "具身智能感知、决策与作业系统", "01")
add(572576, "2026-11-30", "高维量芯完成首轮数千万元融资", "高维量芯完成首轮数千万元融资，由国富量子领投。",
    "高维量芯", "首轮融资（轮次未披露）", "pending", "数千万元人民币", "国富量子（领投）", "量子芯片研发与交付",
    "量子芯片流片、测试与工程化交付", "10", status="needs_verification")
add(572578, "2026-11-30", "光象科技完成数亿元Pre-A轮融资", "光象科技完成数亿元Pre-A轮融资，由春华资本领投。",
    "光象科技", "Pre-A轮", "vc", "数亿元人民币", "春华资本（领投）", "物理原生具身机器人", "具身模型与机器人本体协同研发", "01")
add(572585, "2026-11-30", "华脑安全完成近亿元天使轮融资", "华脑安全完成近亿元天使轮融资。",
    "华脑安全", "天使轮", "early", "近亿元人民币", "上海国投先导、道彤投资", "工业安全脑机接口", "脑信号感知、解码与工业安全预警", "09")
add(572604, "2026-11-30", "Atomni获数千万元天使轮融资", "Atomni完成数千万元天使轮融资，由元禾原点领投。",
    "Atomni", "天使轮", "early", "数千万元人民币", "元禾原点（领投）", "里德堡原子量子计算", "中性原子量子计算硬件与控制系统", "10")
add(572615, "2026-12-01", "中科长空完成数千万元天使轮融资", "中科长空完成数千万元天使轮融资。",
    "中科长空", "天使轮", "early", "数千万元人民币", "中芯聚源、中赢创投、泰亚资本、海南小碧、武汉拇指通", "航空航天动力系统",
    "斜爆轰推进与高超声速动力", "06")
add(572632, "2026-12-01", "HALI BUTTONS完成近千万美元天使轮融资", "HALI BUTTONS完成近千万美元天使轮融资。",
    "HALI BUTTONS", "天使轮", "early", "近千万美元", "源一资本、真知创投、MULAN VENTURES", "Physical AI双智能体系统",
    "物理世界感知与软件智能体协同", "03", currency="USD")

src = source(572643, "2026-12-01", "太空起源再获融资", "太空起源连续完成种子+轮和种子++轮融资，累计数千万元。")
for round_name, investors, suffix in (("种子+轮", "分享投资、天使基石", "seed-plus"), ("种子++轮", "湾兴创投", "seed-plus-plus")):
    EVENTS.append(event("太空起源", "2026-12-01", round_name, "early", "两轮累计数千万元人民币（未拆分）", investors,
                        "可重复使用运载火箭", "火箭总体、液体动力与回收复用技术", src, "06", suffix=suffix, status="needs_verification"))

add(572648, "2026-12-01", "友机技术完成近3亿B轮融资", "友机技术完成近3亿元B轮融资，由中国移动链长基金领投。",
    "友机技术", "B轮", "vc", "近3亿元人民币", "中国移动链长基金（领投）", "机械加工工业AI", "工业模型、工艺知识与智能制造软件", "03")
add(572653, "2026-12-01", "猿声科技完成超亿元新一轮融资", "猿声科技完成超亿元新一轮融资。",
    "猿声科技", "轮次未披露", "pending", "超亿元人民币", "五源资本、线性资本、厚雪资本、速腾聚创", "机器人触觉传感器",
    "柔性触觉传感、电子皮肤与机器人感知", "01", status="needs_verification")

src = source(572655, "2026-12-01", "万象智维OmniMind完成近亿元天使轮融资", "万象智维完成天使轮、天使+轮和天使++轮融资，累计近亿元。")
for round_name, investors, suffix in (("天使轮", "未拆分披露", "angel"), ("天使+轮", "未拆分披露", "angel-plus"), ("天使++轮", "华宝新能等", "angel-plus-plus")):
    EVENTS.append(event("万象智维OmniMind", "2026-12-01", round_name, "early", "三轮累计近亿元人民币（未拆分）", investors,
                        "端侧AI基础设施", "端侧模型部署、推理优化与软硬件协同", src, "02", suffix=suffix, status="needs_verification"))

add(572656, "2026-12-01", "观界启策获数千万元种子轮融资", "观界启策完成数千万元种子轮融资。",
    "观界启策", "种子轮", "early", "数千万元人民币", "三家产业投资方（未具名）", "自主实验室具身系统", "科研机器人、实验自动化与智能决策", "01")
add(572660, "2026-12-01", "智元完成数十亿元新一轮融资", "智元完成数十亿元新一轮融资。",
    "智元", "轮次未披露", "pending", "数十亿元人民币", "多家产业资本及市场化机构", "通用具身机器人", "通用具身模型、机器人本体与运动控制", "01", status="needs_verification")
add(572675, "2026-12-02", "翼华科技完成累计超10亿元融资", "翼华科技本轮获多家机构投资，累计融资超10亿元；本轮金额和轮次未拆分披露。",
    "翼华科技", "轮次未披露", "pending", "累计超10亿元人民币（本轮未拆分）", "小米产投、北京京能、万界数据、建投投资、招银国际、临港数科、中金汇融、鲁信创投、川商基金、京国瑞、金浦投资",
    "高性能网卡与数据中心互连", "高性能网络接口芯片、智能网卡与数据中心互连", "02", status="needs_verification")
add(572690, "2026-12-02", "OmAI联汇完成新一轮融资", "OmAI联汇完成新一轮融资，金额和投资方未完整披露。",
    "OmAI联汇", "轮次未披露", "pending", "未披露", "多家产业资本及专业投资机构（未具名）", "Physical AI基础模型", "物理世界基础模型与智能体", "03", status="needs_verification", currency=None)


RAW_RESULTS = (
    (572564,"2026-11-30","影微创新完成C轮融资，半年融资超20亿","excluded","C轮超出目标轮次"),
    (572570,"2026-11-30","德玛克精工完成超亿元C+轮融资","excluded","C+轮超出目标轮次"),
    (572571,"2026-11-30","奇算光启完成累计近10亿元融资","needs_verification","新一轮融资，具体轮次未披露"),
    (572573,"2026-11-30","仓潮科技获数千万融资","candidate","天使++轮"),
    (572576,"2026-11-30","高维量芯完成首轮数千万元融资","needs_verification","首轮融资，具体轮次未披露"),
    (572578,"2026-11-30","光象科技完成数亿元Pre-A轮融资","candidate","Pre-A轮"),
    (572585,"2026-11-30","华脑安全完成近亿元天使轮融资","candidate","天使轮"),
    (572586,"2026-11-30","新石器获漱玉平民投资入股","excluded","战略入股，金额及融资轮次未披露"),
    (572604,"2026-11-30","Atomni获数千万元天使轮融资","candidate","天使轮"),
    (572606,"2026-12-01","英集动力完成亿元级C轮融资","excluded","C轮超出目标轮次"),
    (572615,"2026-12-01","中科长空完成数千万元天使轮融资","candidate","天使轮"),
    (572624,"2026-12-01","迁移科技完成Pre-C轮系列融资","excluded","Pre-C轮超出目标轮次"),
    (572625,"2026-12-01","中数睿智完成数亿元C轮融资","excluded","C轮超出目标轮次"),
    (572626,"2026-12-01","晟联科完成超亿元战略融资","excluded","纯战略融资"),
    (572632,"2026-12-01","HALI BUTTONS完成近千万美元天使轮融资","candidate","天使轮"),
    (572643,"2026-12-01","太空起源再获融资","candidate","种子+轮及种子++轮"),
    (572648,"2026-12-01","友机技术完成近3亿B轮融资","candidate","B轮"),
    (572653,"2026-12-01","猿声科技完成超亿元新一轮融资","needs_verification","新一轮融资，具体轮次未披露"),
    (572655,"2026-12-01","万象智维OmniMind完成近亿元天使轮融资","candidate","天使、天使+及天使++三轮"),
    (572656,"2026-12-01","观界启策获数千万元种子轮融资","candidate","种子轮"),
    (572660,"2026-12-01","智元完成数十亿元新一轮融资","needs_verification","新一轮融资，具体轮次未披露"),
    (572663,"2026-12-01","OceanBase首轮融资有望超40亿","excluded","预期融资，尚未确认完成"),
    (572675,"2026-12-02","翼华科技完成累计超10亿元融资","needs_verification","本轮金额及轮次未拆分披露"),
    (572687,"2026-12-02","万象智维OmniMind完成三轮融资","excluded","重复报道：与12月1日同一组三轮融资合并"),
    (572689,"2026-12-02","德辰科技首轮战略融资首期落地","excluded","战略融资"),
    (572690,"2026-12-02","OmAI联汇完成新一轮融资","needs_verification","新一轮融资，金额及轮次未披露"),
)


def import_increment() -> dict[str, int]:
    migrate(); timestamp = now()
    display_events = len({(x["company"], x["day"]) for x in EVENTS})
    with connect() as connection, connection:
        industries = {r["code"]: r["industry_id"] for r in connection.execute(
            "SELECT code,industry_id FROM v30_industries WHERE taxonomy_version='V3.8'")}
        connection.execute("""INSERT INTO v35_collection_batches
          (batch_id,batch_name,period_start,period_end,scope_note,status,source_count,raw_source_count,
           new_candidate_count,duplicate_source_count,effective_event_count,vc_event_count,early_event_count,
           pending_round_count,pending_classification_count,started_at,completed_at,created_by,created_at,updated_at)
          VALUES (?,?,?,?,?,'completed',1,26,19,1,16,2,9,5,0,?,?,?,?,?)
          ON CONFLICT(batch_id) DO UPDATE SET status='completed',raw_source_count=26,new_candidate_count=19,
          duplicate_source_count=1,effective_event_count=16,vc_event_count=2,early_event_count=9,
          pending_round_count=5,pending_classification_count=0,completed_at=excluded.completed_at,updated_at=excluded.updated_at""",
          (BATCH_ID,"2026年11月28日至12月2日融资增量","2026-11-28","2026-12-02",
           "中国科技全领域；目标轮次及轮次待核验；投资界融资频道逐篇核验。",timestamp,timestamp,
           "codex_v35_daily_increment",timestamp,timestamp))
        connection.execute("DELETE FROM v35_collection_searches WHERE batch_id=?",(BATCH_ID,))
        connection.execute("DELETE FROM v35_collection_search_results WHERE batch_id=?",(BATCH_ID,))
        for day in ("2026-11-28","2026-11-29","2026-11-30","2026-12-01","2026-12-02"):
            count=sum(1 for x in RAW_RESULTS if x[1]==day)
            accepted=sum(1 for x in RAW_RESULTS if x[1]==day and x[3] not in ("excluded","duplicate"))
            connection.execute("INSERT INTO v35_collection_searches VALUES (?,?,?,?,?,?,?,?,?,?)",
              (uid(),BATCH_ID,day,"投资界","融资频道逐日归档及正文逐篇核验",count,accepted,"completed","正文逐条核验",timestamp))
        for article,day,title,status,reason in RAW_RESULTS:
            month=day[:7].replace('-',''); url=f"https://news.pedaily.cn/{month}/{article}.shtml"
            connection.execute("INSERT INTO v35_collection_search_results VALUES (?,?,?,?,?,?,?,?,?)",
              (str(uuid.uuid5(NAMESPACE,"result|"+url)),BATCH_ID,"投资界",title,url,day,status,reason,timestamp))
        for row in EVENTS:
            candidate_id=str(uuid.uuid5(NAMESPACE,"candidate|"+row["stable_id"]))
            connection.execute("INSERT OR IGNORE INTO v35_historical_candidates VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (candidate_id,BATCH_ID,row["stable_id"],row["company"],row["day"],None,row["round"],row["bucket"],
               row["amount"],row["currency"],row["investors"],row["business"],row["technology"],"B",row["status"],
               "codex_v35_daily_increment",timestamp,timestamp))
            ev=row["source"]; digest=hashlib.sha256((ev["title"]+"\n"+ev["excerpt"]).encode()).hexdigest()
            connection.execute("INSERT OR IGNORE INTO v35_candidate_sources VALUES (?,?,?,?,?,?,?,?,?,?,?)",
              (str(uuid.uuid5(NAMESPACE,candidate_id+"|"+ev["url"])),candidate_id,ev["name"],ev["title"],ev["url"],
               row["day"],ev["excerpt"],1,"accessible",digest,timestamp))
            industry_id=industries[row["industry_code"]]
            connection.execute("INSERT OR IGNORE INTO v35_classification_proposals VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (str(uuid.uuid5(NAMESPACE,"proposal|"+candidate_id)),candidate_id,"existing_taxonomy",None,None,None,
               industry_id,None,None,row["technology"],"匹配V3.8现有一级产业。","企业主营业务与核心技术直接匹配。",
               1,1,"pending","codex_v35_daily_increment",timestamp))
            connection.execute("""INSERT OR REPLACE INTO v37_candidate_classifications
              (candidate_id,taxonomy_version,stable_event_id,original_industry_id,original_field_id,original_topic_id,
               suggested_industry_id,suggested_field_id,suggested_topic_id,company_evidence,source_url,mapping_basis,
               review_status,created_at,created_by) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
              (candidate_id,"V3.8",row["stable_id"],None,None,None,industry_id,None,None,
               row["business"]+"；"+row["technology"],ev["url"],"依据融资报道披露的主营产品与核心技术归入现有一级产业。",
               "approved",timestamp,"codex_v35_daily_increment"))
        summary=json.dumps({"raw_articles":26,"candidate_rows":len(EVENTS),"display_events":display_events,
                            "excluded":9,"duplicate_reports":1},ensure_ascii=False)
        existing=connection.execute("SELECT 1 FROM audit_logs WHERE action='import_v35_nov28_dec02' AND entity_id=?",(BATCH_ID,)).fetchone()
        if existing:
            connection.execute("UPDATE audit_logs SET after_json=? WHERE action='import_v35_nov28_dec02' AND entity_id=?",(summary,BATCH_ID))
        else:
            connection.execute("INSERT INTO audit_logs VALUES (?,?,?,?,?,?,?,?,?,?)",
              (uid(),"codex_v35_daily_increment","import_v35_nov28_dec02","v35_collection_batch",BATCH_ID,None,summary,
               "Five-day verified increment through 2026-12-02; duplicate report consolidated.",None,timestamp))
    return {"raw_articles":len(RAW_RESULTS),"candidate_rows":len(EVENTS),"display_events":display_events}


if __name__ == "__main__":
    print(json.dumps(import_increment(),ensure_ascii=False))
