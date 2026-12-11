"""Build the 18-page report from repository documentation and measured evidence.
Run from any directory: python scripts/build_report.py
"""
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from mobility.analytics import aggregate
from mobility.decision import compare


def main():
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
    from reportlab.graphics.shapes import Drawing, Rect, String, Line
    snapshot = json.loads((ROOT/'data/weekly/curated/snapshot.json').read_text())
    evidence = json.loads((ROOT/'artifacts/run_evidence.json').read_text())
    docs = lambda name: (ROOT/'docs'/name).read_text()
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='BodyLocal',fontName='Helvetica',fontSize=10.5,leading=16,spaceAfter=12,textColor=colors.HexColor('#203b35')))
    styles.add(ParagraphStyle(name='SmallLocal',fontName='Helvetica',fontSize=8,leading=11,spaceAfter=6))
    styles.add(ParagraphStyle(name='CoverLocal',fontName='Helvetica-Bold',fontSize=32,leading=39,textColor=colors.HexColor('#126b56'),spaceAfter=24))
    story=[]
    chapters=[]
    def p(text,style='BodyLocal'):
        text=escape(text).replace('\n','<br/>')
        text=re.sub(r'\*\*(.*?)\*\*',r'<b>\1</b>',text)
        text=re.sub(r'`([^`]+)`',r'<font face="Courier">\1</font>',text)
        return Paragraph(text,styles[style])
    def table(rows,widths=None):
        obj=Table([[p(str(x),'SmallLocal') for x in row] for row in rows],colWidths=widths,repeatRows=1,hAlign='LEFT')
        obj.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e4f0e9')),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#ccdcd1')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
        return obj
    def markdown(text):
        # Render report prose and pipe tables; fenced snippets are plain readable text.
        result=[];lines=text.strip().splitlines();i=0
        while i<len(lines):
            line=lines[i]
            if line.startswith('|'):
                rows=[]
                while i<len(lines) and lines[i].startswith('|'):
                    cells=[v.strip() for v in lines[i].strip('|').split('|')]
                    if not all(re.fullmatch(r'[:\- ]+',c or '-') for c in cells): rows.append(cells)
                    i+=1
                if rows:
                    n=len(rows[0]);result.append(table(rows,[480/n]*n));result.append(Spacer(1,10))
                continue
            if not line.strip() or line.startswith('```'):
                i+=1;continue
            if line.startswith('#'):
                result.append(Paragraph(escape(line.lstrip('# ').strip()),styles['Heading3']));i+=1;continue
            para=[]
            while i<len(lines) and lines[i].strip() and not lines[i].startswith(('|','#','```')):
                para.append(lines[i]);i+=1
            if para:result.append(p('\n'.join(para)))
        return result
    def chapter(title,content=None,items=None):
        if story:story.append(PageBreak())
        chapters.append(title)
        story.append(Paragraph(escape(title),styles['Heading1']))
        story.append(Spacer(1,12))
        story.extend(markdown(content) if content else items or [])
    def between(text,start,end=None):
        value=text.split(start,1)[1]
        return value.split(end,1)[0] if end else value
    summary=snapshot['summary'];quality=snapshot['quality']
    metadata=snapshot['metadata']
    def section(text,title):
        return text.split('## '+title+'\n',1)[1].split('\n## ',1)[0]
    engineering=docs('ENGINEERING.md');card=docs('DATASET_CARD.md');req=docs('REQUIREMENTS.md')
    def show(value,digits=2):
        return 'Unavailable' if value is None else f'{value:,.{digits}f}'
    import xml.etree.ElementTree as ET
    test_path=ROOT/'artifacts/tests.xml'
    test_status='No test XML supplied; rerun tests.'
    if test_path.exists():
        suites=ET.parse(test_path).getroot()
        cases=list(suites.iter('testcase'))
        skipped=sum(c.find('skipped') is not None for c in cases)
        failed=sum(c.find('failure') is not None or c.find('error') is not None for c in cases)
        test_status=f'{len(cases)-skipped-failed} passed, {skipped} skipped, {failed} failed in latest test XML.'
    chapter('TransitScope',items=[Spacer(1,40),Paragraph('Urban Mobility Analytics<br/>and Public Transport<br/>Reliability Platform',styles['CoverLocal']),p('Big Data Analytics ESE · Project 3 · Group 3'),p('MUGUNTHAN T\nDATLA JAYA SURYA VARMA\nDARSHAN PREMRAJ\nFAUSTENA S\nVISHWA KARTHICK S'),Spacer(1,20),p('MassDOT / MBTA historical GTFS and GTFS-Realtime archive sample. Independent student application; no agency endorsement. Observations and hypothetical scenarios are distinguished.'),p(f"Evidence: {snapshot['generated_at']}\nExecuted engine: {snapshot['engine']}\nSpark verified in latest run: {evidence['spark_verified']}\nTests: {test_status}"),p('Source: repository documentation, source exports and measured run evidence. Roles are allocated equally; individual review, instructor approval, video and viva remain team actions. Regenerate after final verification.')])
    chapter('1. Executive summary',f'''TransitScope is a local decision-support application for a transport operations planner investigating route reliability and comparing fleet/headway requirements. It joins archived GTFS timetables with recorded stop-detection proxies and presents source-aware metrics through a filterable dashboard.

The default data is externally sourced from MassDOT/MBTA's LAMP archive. It replaces the initial all-synthetic demonstration. Seven daily agency performance files cover 8–14 May 2023 and contain 240,771 stop-event rows across eight routes. Three date-applicable GTFS archives provide exact calendar-active schedules. The processed grid contains {quality['accepted_rows']:,} scheduled calls and {summary['scheduled_trips']:,} selected trips. Current counts come from the executed pipeline. Synthetic data remains only in isolated tests and optional exercises.

The measured reference output contains {summary['observed_calls']:,} trusted observed calls. Sample on-time percentage is {show(summary['on_time_pct'])}%, median delay {show(summary['median_delay_seconds'],0)} seconds and p90 delay {show(summary['p90_delay_seconds'])} seconds. These describe a selected historical week, not official agency performance. Missing cancellation labels remain unavailable rather than becoming zero cancellations.

The pipeline preserves raw/source provenance, quarantines mismatches and implausible payloads, computes direction/origin-safe headways and supports a substantive Spark window/join/SQL/Parquet path with reference parity. The rules component compares editable baseline/proposed headways under explicit cycle/fleet assumptions. One historical week does not by itself validate a generalisable delay predictor or causal service improvement.

Latest verification: {test_status} Latest evidence engine is {evidence['engine']}; Spark verified flag is {evidence['spark_verified']}. Local sandbox sockets prevent full Spark/browser execution; unrestricted CI/laptop results must be distinguished from source-code availability. The report reads those evidence files and does not invent success.''')
    proposal=docs('PROPOSAL.md')
    chapter('2. Business case and scope',proposal.split('**Business questions:**')[0])
    chapter('3. Functional requirements',section(req,'Functional'))
    chapter('4. Quality targets and analytical questions',section(req,'Non-functional')+'\n\n**Business questions:**'+between(proposal,'**Business questions:**','**Candidate KPIs:**'))
    chapter('5. Data provenance and licence',section(card,'Provenance'))
    chapter('6. Data dictionary and time semantics',section(card,'Fields')+'\n\nAll timestamps are interpreted in the service timezone America/New_York, with original Unix timestamps retained in the source export. Arrival-time comparisons use the matching trip schedule and service date. Original stop sequence is preserved; normalized rank permits origin and full-trip completeness logic across different trip lengths. The importer restricts support to unique trip-stop keys and fails explicitly for unsupported looping structures.')
    chapter('7. Source selection and observation method',section(card,'Ingestion')+'\n\n'+section(card,'Limitations'))
    architecture=Drawing(480,235)
    labels=['Seven daily stop-event files + archived GTFS','Active service calendar + exact ID join','Validate / quarantine / retain unknown calls','Spark window + join + SQL → Parquet + parity','Atomic snapshot → API / dashboard / scenarios']
    for i,label in enumerate(labels):
        y=200-i*45
        architecture.add(Rect(20,y,440,30,rx=5,fillColor=colors.HexColor('#e4f0e9'),strokeColor=colors.HexColor('#126b56')))
        architecture.add(String(240,y+11,label,textAnchor='middle',fontSize=10))
        if i<4:architecture.add(Line(240,y,240,y-15,strokeColor=colors.HexColor('#126b56')))
    chapter('8. Modular architecture',items=[architecture,p('Generation, source import, validation, analytics, Spark execution, decision rules, orchestration and serving are separate modules. The main path uses actual external source fields; synthetic generation is reserved for known-value tests. This separation keeps the project explainable and permits broader source archives without rebuilding the frontend.'),p('The UI consumes a stable snapshot and never starts Spark per filter. A successful processing run publishes JSON atomically. Intermediate files are not a transaction, and concurrent writers are unsupported. Large deployments should query partitioned/preaggregated storage rather than reread a complete JSON file for each request.'),p('The local reference path is labelled python. The explicit Spark path must complete processing and parity before publishing engine=spark. Source-code availability alone is not execution evidence. The API preserves provenance in JSON and exported CSV, and keeps historical observations separate from scenario estimates.')])
    chapter('9. Data quality and failure handling',section(engineering,'Data quality'))
    chapter('10. Meaningful Spark processing',section(engineering,'Spark'))
    chapter('11. KPI formulas and denominators',section(card,'KPIs'))
    ranks=aggregate(snapshot['calls'],('route_id',))
    rows=[['Route','Trips','On-time %','Median s','P90 s']]+[[r['route_id'],r['scheduled_trips'],show(r['on_time_pct']),show(r['median_delay_seconds'],0),show(r['p90_delay_seconds'],1)] for r in ranks]
    graphic=Drawing(480,120)
    for i,r in enumerate(ranks):
        y=102-i*15
        graphic.add(String(5,y,r['route_id'],fontSize=8))
        graphic.add(Rect(75,y-2,(r['on_time_pct'] or 0)*3,9,fillColor=colors.HexColor('#126b56'),strokeColor=None))
        graphic.add(String(385,y,show(r['on_time_pct'])+'%',fontSize=8))
    chapter('12. Measured descriptive results',items=[p('Results below are recomputed from the supplied historical extract. They are sample-specific metrics using a project on-time threshold, not an official MBTA scorecard.'),table(rows,[90,60,110,110,110]),Spacer(1,15),graphic,p(f"Trusted observed calls: {summary['observed_calls']:,}; unknown-call rate: {show(summary['unknown_call_pct'])}%; full-trip telemetry: {show(summary['completion_pct'])}%; observed distinct-stop coverage: {show(summary['observed_stop_coverage_pct'])}%. High stop coverage does not mean complete call coverage. Missing cancellation labels remain unavailable."),p(f"The sample's early-call share is {show(summary['early_call_pct'])}%, which motivates a schedule/feed-semantics audit before any operational conclusion. One week, processed-event semantics and excluded schedule IDs prevent network-wide generalisation. The latest {evidence['engine']} pipeline took {evidence['elapsed_seconds']} seconds; this single run is not a benchmark or SLA.")])
    chapter('13. Decision rules, baseline and evaluation',section(engineering,'Decision'))
    app_text=section(engineering,'Application')
    screenshot=ROOT/'artifacts/screenshots/01-overview.png'
    if screenshot.exists():
        from reportlab.platypus import Image
        from reportlab.lib.utils import ImageReader
        width,height=ImageReader(str(screenshot)).getSize()
        chapter('14. Application and actual browser capture',items=[p(app_text.split('\n\n')[0]),Image(str(screenshot),width=480,height=480*height/width),Spacer(1,12),p('Actual browser capture from the verification run. Additional route-filtered and feasible/infeasible scenario captures are retained under artifacts/screenshots. Maps show stop locations, not inferred track geometry. See ACCEPTANCE.md for manual scenarios.')])
    else:
        chapter('14. Application and user workflow',app_text+'\n\nNo rendered browser capture is supplied by the local sandbox. The optional browser script captures actual screens in CI/on a laptop; regenerate this report afterward to include its screenshot. No screenshot is fabricated.')
    chapter('15. Tests and operational evidence',section(engineering,'Testing')+f'\n\nLatest recorded XML: **{test_status}** Spark flag in latest run: **{evidence["spark_verified"]}**. Inspect the actual CI result and artifacts rather than inferring success from this report.')
    chapter('16. Operations, privacy and responsible use',section(engineering,'Operations')+'\n\n'+docs('AI_DISCLOSURE.md').split('# AI assistance disclosure',1)[1].split('\n\nThe team must')[0])
    chapter('17. Conclusions, roadmap and references',section(engineering,'Roadmap')+'''\n\nPrimary source links:\nhttps://github.com/mbta/lamp/tree/88a4ad2bf79b23b1f951eb9921f91edd16937758\nhttps://performancedata.mbta.com/\nhttps://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf\nhttps://gtfs.org/documentation/schedule/reference/\nhttps://archive.apache.org/dist/spark/docs/3.5.3/api/python/getting_started/install.html\nhttps://docs.python.org/3/library/http.server.html\n\nUpdated 11 December 2026. Exact source file URLs and SHA256 checksums are included with the source exports. Run evidence, test XML and source-to-timestamp tests provide implementation-specific evidence. Team contributions, approval and presentation remain external academic tasks.''')
    out=ROOT/'artifacts/TransitScope_Report.pdf'
    def footer(canvas,doc):
        canvas.setStrokeColor(colors.HexColor('#ccdcd1'));canvas.line(50,40,545,40)
        canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#61726e'))
        canvas.drawString(50,27,'TransitScope | Group 3 | Historical sample, independent student application')
        canvas.drawRightString(545,27,str(doc.page))
    doc=SimpleDocTemplate(str(out),pagesize=(595.28,841.89),rightMargin=55,leftMargin=55,topMargin=50,bottomMargin=55,title='TransitScope — Project 3 Report',author='Group 3')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    (ROOT/'artifacts/report_contents.json').write_text(json.dumps(dict(sections=chapters,source='scripts/build_report.py + docs + run evidence',engine=evidence['engine']),indent=2))
    print(out)


if __name__=='__main__':
    main()
