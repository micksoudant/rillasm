"""Audit saved evidence after a campaign. No compilation, network, or Git required."""
import hashlib
import json
from pathlib import Path
from statistics import median

ROOT=Path(__file__).resolve().parents[1]
BENCH=ROOT/"bench"


def read(name):
    return json.loads((BENCH/(name+".json")).read_text())


def require(ok,what):
    if not ok:
        raise ValueError(f"Evidence check failed for {what}")


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def verify_ten():
    freeze=read("ten/freeze")
    answers=read("ten/answers")
    metrics=read("ten/metrics")
    modes=("plain","ascii","han","rust","go","old")
    expected={f"{block}{letter}":m for block in (1,2,3) for letter,m in zip("abcdef",modes)}
    require(len(answers)==18 and {r["id"]:r["mode"] for r in answers}==expected,"trial assignments")
    def fingerprint(s):
        return hashlib.sha256(s.encode()).hexdigest()
    for path,h in freeze["sources"].items():
        if path.startswith("bench/ten/"):
            require(digest(ROOT/path)==h,path)
    finalists={str(i):{} for i in range(1,11)}
    for row in answers:
        key,m=row["id"],row["mode"]
        require(fingerprint(row["packet"])==freeze["packets"][key],key+" packet")
        ids=set(finalists)-({"6","9","10"} if m=="old" else set())
        require(set(row["tasks"])==ids,key+" tasks")
        for task,attempts in row["tasks"].items():
            require(len(attempts)==1,(key,task,"observed first drafts"))
            a=attempts[0]
            require(a["compiled"] and a["public"] and a["hidden"] and a["feedback"]==f"@@{task} ok\n"
                    and a["elapsed_ms"]>=a["ms"]>0,(key,task,"outcome"))
            if m in modes[:3]: require(a["arm"],(key,task,"AArch64"))
            finalists[task][m+"/"+key]=fingerprint(a["source"])
    for m in modes:
        stats=metrics["outcomes"][m]
        n=21 if m=="old" else 30
        require(stats["authors"]==3 and stats["first"]==stats["final"]==stats["submissions"]==n,m)
        for enc in ("cl100k_base","o200k_base"):
            v=metrics["tokens"][enc][m]
            require(sum(v["source_final_by_task"].values())==v["source_all"]==v["source_final"]
                    and v["proxy"]==v["packet"]+v["source_all"]+v["feedback"]
                    and v["per_correct"]["value"]==round(v["proxy"]/n,6),(enc,m))
    repeat=read("ten/repeat")
    require([r["name"] for r in repeat["results"]]==list("1234578"),"historical tasks")
    for row in repeat["results"]:
        t=row["name"]
        require([row["input"],row["output"]]==freeze["oracles"][t]["speed"][0],"historical fixture")
        for key in ("1f","2f","3f"):
            require(row["text"][key+"old"]==row["text"][key+"plain"],(key,t,"linked code"))
            for k in (key+"old",key+"plain"):
                require(row["source"][k]==finalists[t]["old/"+key] and len(row["samples_ms"][k])==11 and
                        len(row["build_ms"][k])==5 and median(row["build_ms"][k])==row["median_build_ms"][k],
                        (key,t,"paired builds"))
    for name in ("ten/timing","stable/ten"):
        verify_finalists(read(name),finalists,freeze)


def verify_finalists(timing,finalists,freeze):
    require(timing["answers_sha256"]==digest(BENCH/"ten/answers.json"),"trial timing input")
    require([r["task"] for r in timing["results"]]==list(range(1,11)),"trial timing tasks")
    for row in timing["results"]:
        t=str(row["task"])
        require(row["sources"]==finalists[t] and [row["input"],row["output"]]==freeze["oracles"][t]["speed"][0],
                (t,"trial timing sources and fixture"))
        for k in finalists[t]:
            build=row["build_ms"][k]
            require(len(build)==3 and min(build)>0 and median(build)==row["median_build_ms"][k]
                    and len(row["samples_ms"][k])==7 and row["peak_kib"][k]>0,(t,k,"timing"))
        for m,v in row["by_mode"].items():
            keys=[k for k in finalists[t] if k.startswith(m+"/")]
            require(len(keys)==v["n"]==3 and v["build_ms"]==median(row["median_build_ms"][k] for k in keys)
                    and v["runtime_ms"]==median(row["median_ms"][k] for k in keys)
                    and v["peak_kib"]==median(row["peak_kib"][k] for k in keys),(t,m,"summary"))


def verify_startup():
    builds=read("startup/build")
    ten=read("ten/timing")
    require(len(builds["results"])==10 and builds["control"]=="16b0eba","build comparison")
    for a,b in zip(builds["results"],ten["results"],strict=True):
        t=a["task"]
        require(t==b["task"] and a["input"]==b["input"] and a["output"]==b["output"],(t,"build input"))
        require(set(a["elf"])==set("123") and all(len(h)==64 for h in a["elf"].values()),(t,"build identity"))
        for mode,group in [("before","plain/a"),("plain","plain/a"),("go","go/e"),("rust","rust/d")]:
            for n in "123":
                key=mode+n
                require(a["sources"][key]==b["sources"][group[:-1]+n+group[-1]]
                        and len(a["samples_ms"][key])==4,(t,key,"matched draft"))
            require(a["by_mode"][mode]==median(a["median_ms"][mode+n] for n in "123"),(t,mode,"build summary"))
    probe=read("startup/check")
    require([r["name"] for r in probe["results"]]==["check","failure","records","build"],"startup probes")
    require(all(len(s)==15 for r in probe["results"] for s in r["samples_ms"].values()),"startup repetitions")


def verify_storage():
    report=read("storage/results")
    require(report["caller"]==digest(BENCH/"storage/check.c"),"storage caller")
    require(report["lengths"]==[0,257] and report["input_offsets_words"]==[0,1,-1,7,-7,300],"storage cases")
    routes={"x86-64-gcc","aarch64-gcc","portable-gcc","avx2-gcc",*(f"avx2-direct{u}" for u in (1,2,4,8))}
    require(set(report["results"])==routes,"storage targets")
    for tag,row in report["results"].items():
        kernel="avx2" if "direct" in tag else "gcc"
        require(row["calls"]==3612 and len(row["asm"])==64 and
                row["routes"]==dict(dot=kernel,mix=kernel,square="gcc",spread="gcc"),tag)
    stress=read("storage/stress")
    require(set(stress["calls"])==set("01248") and len(stress["lengths"])==19 and
            stress["expressions"]==500 and all(sum(v.values())==19000 for v in stress["calls"].values()),
            "storage stress counts")
    for name in ("storage/check","contract/check","contract/inference-check","surface/check","releases/launcher","candidate/check"):
        for a,b in zip(read("startup/check")["results"],read(name)["results"],strict=True):
            require((a["name"],a["output"])==(b["name"],b["output"]) and
                    a["samples_ms"].keys()==b["samples_ms"].keys() and
                    all(len(v)==15 for v in b["samples_ms"].values()),name+" CLI")


def verify_inference():
    tone=read("contract/tone")
    text=(BENCH/"contract/tone.rill").read_bytes()
    require(tone["baseline"]=="71198c5" and hashlib.sha256(text).hexdigest()==tone["explicit"]
            and hashlib.sha256(text.replace(b":f32=",b"=")).hexdigest()==tone["compact"],"tone source")
    require(tone["tokens"]=={"o200k_base":[71,63],"cl100k_base":[71,63]} and
            tone["cases"]==65546 and set(tone["assembly"])=={"x86-64","aarch64"},"tone comparison")
    grid=read("contract/differential")
    require(grid["baseline"]==tone["baseline"] and grid["cases"]==22758 and
            grid["accepted_before"]==4128 and grid["new"]==592 and len(grid["lost"])==18 and
            all(" if True else " in s and e=="E_MISMATCH" for s,e in grid["lost"].items()) and
            grid["accepted_after"]==grid["accepted_before"]+grid["new"]-len(grid["lost"]),
            "expression changes")
    require(grid["changed"]==230 and len(set(grid["outputs"].values()))==1 and
            set(grid["outputs"])=={f"{target}-{version}" for target in tone["assembly"]
                                  for version in ("before","after")},"expression outputs")


def verify_rebuild(group):
    root=BENCH/"rebuild"
    freeze=read(group+"/freeze")
    answers=read(group+"/answers")
    outcomes=read(group+"/results")
    controls=read("rebuild/controls")
    oracle=read("rebuild/oracle")
    cost=read(group+"/metrics")
    timing=read(group+"/timing")
    def fingerprint(text):
        return hashlib.sha256(text.encode()).hexdigest()
    if group=="guide":
        previous=read("rebuild/freeze")
        for key,diff in [("tools",set()),("protocol",{"study.py","instructions.txt"}),
                         ("package",{"skills/rillasm/SKILL.md","skills/rillasm/references/graphics.md"})]:
            a,b=previous[key],freeze[key]
            require({k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}==diff,("guide",key))
        for path,name in [("SKILL.md","entry.md"),("references/graphics.md","graphics.md")]:
            require(freeze["package"]["skills/rillasm/"+path]==digest(BENCH/"guide"/name),path)
    for path,h in freeze["protocol"].items():
        if group=="guide" and path in ("study.py","instructions.txt"): continue
        if not path.startswith("../../"):
            require(digest(root/path)==h,("game protocol",path))
    original=freeze["protocol"]["../../apps/skylark.rill"]
    ref=controls["reference"]["checks"]
    require(ref["video"]["sha256"]==oracle["video"] and ref["trace"]["bench"]["sha256"]==oracle["bench"]
            and ref["trace"]["scenes"]==oracle["scenes"] and ref["trace"]["sky"]==oracle["sky"],"game oracle")
    require(ref["native"]==ref["arm"]==[dict(frames=r["frames"],sha256=r["sha256"]) for r in oracle["runs"]]
            and sum(r["frames"] for r in ref["arm"])==1008,"gameplay")
    require(set(freeze["authors"])==set(answers)==set(outcomes)==set(cost["authors"]),"game assignments")
    sources={"original":original}
    for author,events in answers.items():
        tries=outcomes[author]
        require(events[0]["cmd"]=="open" and len(tries)<=freeze["limit"],author)
        index=0
        src=""
        for event in events:
            cmd=event["cmd"]
            text=event["answer"]
            if cmd=="open":
                prefix=(root/"brief.txt").read_text()+"\n"
                require(text.startswith(prefix) and fingerprint(text[len(prefix):])==
                        freeze["package"]["skills/rillasm/SKILL.md"],"game packet")
            elif cmd.startswith("ref "):
                key=cmd.split()[1]
                require(fingerprint(text)==freeze["package"]["skills/rillasm/references/"+key+".md"],cmd)
            elif cmd=="show":
                require(src==text,"shown draft")
            else:
                row=tries[index]
                index+=1
                if cmd=="submit":
                    src=event["payload"]
                elif cmd=="edit" and row["feedback"]!="invalid edit, previous source retained":
                    for old,new in json.loads(event["payload"]):
                        require(src.count(old)==1,"edit")
                        src=src.replace(old,new)
                require(event["source"]==src and row["source"]==fingerprint(src) and
                        row["feedback"]+"\n"==text and event["compiled"]==row["compiled"]
                        and event["public"]==row["public"],(author,index))
                require(row["passed"]==(row["public"] and row.get("checks")==ref),(author,index,"score"))
        summary=cost["authors"][author]
        require(index==len(tries)==summary["attempts"] and summary["first"]==bool(tries and tries[0]["passed"])
                and summary["final"]==bool(tries and tries[-1]["passed"]),(author,"attempts"))
        if summary["final"]: sources[author]=fingerprint(src)
    require(cost["correct"]==len(sources)-1,"game successes")
    if group=="guide":
        sources={"original":original,**{"guide-"+k:h for k,h in sources.items() if k!="original"},
                 **{"prior-"+k:h for k,h in read("rebuild/timing")["sources"].items() if k!="original"}}
    for enc in ("cl100k_base","o200k_base"):
        info=cost["proxy"][enc]
        require(set(info["authors"])==set(answers) and
                all(sum(v["parts"].values())==v["total"] for v in info["authors"].values()) and
                sum(v["total"] for v in info["authors"].values())==info["total"] and
                info["per_correct"]==(info["total"]/cost["correct"] if cost["correct"] else None),enc)
    check_game_timing(sources,timing)
    if group=="guide":
        repeat=read("guide/repeat")
        check_game_timing(sources,repeat)
        require(timing["elf"]==repeat["elf"] and timing["linked_text"]==repeat["linked_text"],"repeat builds")
        extra=read("guide/testmode")
        src=answers["one"][-1]["source"]
        old="if test:key=2 if frame%32<12 else 0"
        require(src.count(old)==1,"test-mode input defect")
        fixed=src.replace(old,"if test and frame%32<12:key=2")
        require(extra["sources"]==dict(sources,repair=fingerprint(fixed)) and
                extra["repair"]==controls["reference"],"test-mode repair")
        expected=extra["expected"]
        require({k:v["frames"] for k,v in expected.items()}==dict(idle=160,live=160,quit=5)
                and len({v["sha256"] for v in expected.values()})==3,"test-mode scenarios")
        require(set(extra["results"])==set(extra["sources"]),"test-mode coverage")
        require(extra["failures"]==[["guide-one",cpu,"live"] for cpu in ("x86-64","aarch64")],
                "test-mode failures")
        for label,runs in extra["results"].items():
            want=expected if label!="guide-one" else dict(expected,live=expected["idle"])
            require(runs=={"x86-64":want,"aarch64":want},(label,"test-mode frames"))


def check_game_timing(sources,timing):
    require(timing["sources"]==sources,"game finalists")
    for k in sources:
        require(timing["linked_text"][k]>0 and len(timing["elf"][k])==64 and
                set(timing["timing"][k])=={"build_ms","snapshot_ms","wall_ms","mean_ns","p50_ns",
                                           "p95_ns","p99_ns","rss_kib"},k)
        for key,v in timing["timing"][k].items():
            data=v["samples"]
            require(len(data)=={"build_ms":7,"rss_kib":3}.get(key,15) and min(data)>0 and
                    median(data)==v["median"] and median(abs(x-v["median"]) for x in data)==v["mad"],(k,key))


def verify_repair():
    freeze=read("repair/freeze")
    answers=read("repair/answers")
    scores=read("repair/scores")
    metrics=read("repair/metrics")
    modes=("plain","ascii","han","rust","go")
    assigned={f"{i}{letter}":m for i in (1,2,3) for letter,m in zip("abcde",modes)}
    require(freeze["assignments"]==assigned and freeze["budget"]==8 and
            set(assigned)==set(answers)==set(scores)==set(metrics["outcome"]),"repair assignments")
    for path,h in freeze["files"].items():
        if path.startswith("bench/repair/"):
            require(digest(ROOT/path)==h,path)
    require(set(freeze["assembly"])=={f"{n}/{t}" for n in (1,2) for t in ("aarch64","x86-64")}
            and all(len(bytes.fromhex(h))==32 for h in freeze["assembly"].values()),"assembly controls")
    require(len(freeze["negative"])==7 and all(v.startswith("hidden ") for v in
            freeze["negative"].values()),"repair negative controls")
    groups={"public":3,"hidden":24,"speed":1}
    for stage in ("1","2"):
        require({g:len(v) for g,v in freeze["fixtures"][stage].items()}==groups,"repair fixtures")
    def fingerprint(src):
        return hashlib.sha256(src.encode()).hexdigest()
    sources={}
    for key,m in assigned.items():
        row=answers[key]
        seed=row["seed"]
        control=freeze["controls"][m]
        require(row["mode"]==m and fingerprint(seed["packet"])==control["packet"] and
                seed["feedback"]==control["diagnostic"]+"\n" and seed["ms"]>0,key+" starter")
        src=seed["packet"].split("\nCurrent function\n",1)[1]
        edits=row["edits"]
        require(fingerprint(src)==control["sources"][0] and len(edits)==len(scores[key])==2
                and edits[0]["feedback"].startswith("Stage 1 ok.\nStage 2.")
                and edits[1]["feedback"]=="done\n",key+" stages")
        sources[key]=[]
        times=[]
        for stage,(e,r) in enumerate(zip(edits,scores[key]),1):
            for old,new in json.loads(e["payload"]):
                require(old and src.count(old)==1,key+" replacement")
                src=src.replace(old,new)
            require(e["stage"]==stage and e["source"]==src and e["valid"] and e["compiled"]
                    and e["public"] and e["elapsed_ms"]>=e["ms"]>0,key+" edit")
            times.append(e["elapsed_ms"])
            sources[key].append(fingerprint(src))
            expected=dict(stage=stage,source=sources[key][-1],passed=True,native=dict.fromkeys(groups,""))
            if m in modes[:3]:
                expected["arm"]=dict.fromkeys(groups,"")
            require(r==expected,key+" scores")
        require(times[0]<times[1] and metrics["outcome"][key]==dict(first=[True,True],
                final=[True,True],passed=True,attempts=[1,1],invalid=0,failed=0,
                elapsed_ms=times[-1],first_correct_ms=times),key+" outcome")
    for enc in ("cl100k_base","o200k_base"):
        v=metrics["proxy"][enc]
        for m in modes:
            keys=[k for k in assigned if assigned[k]==m]
            authors=[v["authors"][k] for k in keys]
            for a in authors:
                require(a["total"]==sum(a["parts"].values()) and len(a["functions"])==2 and
                        min(a["functions"])>0,(enc,m,"author"))
            total=sum(a["total"] for a in authors)
            feedback=sum(a["parts"][p] for a in authors for p in ("seed","feedback"))
            require(v["by_mode"][m]==dict(total=total,first=3,correct=3,edits=6,
                    per_correct=round(total/3,4),excluding_responses=round((total-feedback)/3,4),
                    edits_per_correct=round(sum(a["parts"]["edits"] for a in authors)/3,4),
                    final_median=median(a["functions"][1] for a in authors),
                    elapsed_median_ms=median(metrics["outcome"][k]["elapsed_ms"] for k in keys)),
                    (enc,m,"repair summary"))
    def check_samples(values,n,mid,mad):
        require(len(values)==n and min(values)>0 and median(values)==mid and
                median(abs(x-mid) for x in values)==mad,"repair timing samples")
    phases=("diagnose","repair","edit","repeat","clean")
    for name in ("repair/timing","repair/repeat","stable/timing","stable/repeat"):
        report=read(name)
        run=report["runtime"]
        require(report["sources"]==sources and run["status"]==0 and
                [run["input"],run["output"]]==freeze["fixtures"]["2"]["speed"][0] and
                run["bytes"]==run["output_bytes"]==3145728,name+" repair timing inputs")
        values={}
        for key in assigned:
            values[key]={}
            for p in phases:
                b=report["build_ms"][key][p]
                check_samples(b["samples"],5,b["median"],b["mad"])
                values[key][p]=b["median"]
            check_samples(run["samples_ms"][key],11,run["median_ms"][key],run["mad_ms"][key])
            rss=report["rss_kib"][key]
            require(len(rss)==3 and min(rss)>0 and report["linked_text"][key]>0,key+" resource use")
            values[key].update(runtime=run["median_ms"][key],rss_kib=median(rss),text=report["linked_text"][key])
        for m in modes:
            rows=[values[k] for k in assigned if assigned[k]==m]
            require(report["by_mode"][m]=={p:median(r[p] for r in rows) for p in rows[0]},
                    (m,name,"repair timing"))


def verify_surface():
    data=read("surface/results")
    matrix=read("surface/conformance")
    require(matrix==dict(read("lanes/conformance"),version="RillASM 0.5.0"),"0.5 matrix")
    compat=read("surface/compat")
    require(len(compat)==66 and all(len(bytes.fromhex(h))==32 for h in compat.values()),"0.5 compatibility")
    forms=["authored","compact","expanded","ascii","ascii_short","han","han_short"]
    for folder,size in (("apps",11),("examples",5)):
        paths=sorted((ROOT/folder).glob("*.rill"))
        require(len(paths)==size,"0.5 corpus")
        totals={f:dict.fromkeys(("bytes","characters","o200k_base","cl100k_base"),0) for f in forms}
        for path in paths:
            name=path.relative_to(ROOT).as_posix()
            row=data["programs"][name]
            counts=row["counts"]
            require(row["verified"]==forms and set(counts)==set(forms) and
                    counts["authored"]["sha256"]==digest(path) and len(bytes.fromhex(row["header"]))==32,name)
            for form in forms:
                for k in totals[form]:
                    require(counts[form][k]>0,(name,form,k))
                    totals[form][k]+=counts[form][k]
            targets={"x86-64","dispatch","native","avx2","portable"}
            if path.stem!="skylark":
                targets.add("aarch64")
            if path.stem=="kernels":
                targets.update(("direct-1","direct-2","direct-4","direct-8","gcc-avx2"))
            require(set(row["assembly"])==targets,name+" routes")
            for t,asm in row["assembly"].items():
                require(len(bytes.fromhex(asm["sha256"]))==32 and asm["backends"],(name,t))
                if t.startswith("direct-"):
                    require(set(asm["backends"].values())=={"avx2"},(name,t,"fallback"))
                if t in ("x86-64","dispatch","aarch64") or (t=="avx2" and path.stem=="kernels"):
                    require(asm["sha256"]==compat[name+"/"+t],(name,t,"compatibility"))
        require(totals==data["totals"][folder],folder+" surface totals")
    require(len(data["programs"])==16,"0.5 program count")


def verify_distribution(version,commit,archive_digest,files,size,baseline):
    report=read("releases/"+version)
    meta=dict(archive=f"rillasm-{version}.tar",commit=commit,version=version,
              files=files,bytes=size,sha256=archive_digest)
    require(report["first"]==report["second"]==meta,version+" reproducibility")
    manifest=report["manifest"]
    require(manifest["version"]==version and manifest["commit"]==commit and manifest["schema"]==1 and
            len(manifest["files"])==files and all(len(bytes.fromhex(h))==32 for h in manifest["files"].values()),
            version+" manifest")
    for f in ("rill","README.md","skills/rillasm/SKILL.md","skills/rillasm/scripts/rill.py",
              "tools/install_check.py","tools/conformance.py","docs/schema/1/response.json"):
        require(f in manifest["files"],version+" "+f)
    require(report["installation"]==dict(commit=commit,files=files,diagnostic="E_ARITY",symbol="lines.add",
            project_tests=3,cache=["miss","hit","miss"],matrix=baseline),version+" install")
    require(report["rejected"]==["extra","changed","mode","missing"],version+" altered package")


def verify_candidate():
    report=read("candidate/migration")
    require(report["version"]=="RillASM 0.9.0" and
            read("candidate/conformance")==dict(read("surface/conformance"),version=report["version"]),
            "candidate matrix")
    reference_files=read("surface/results")["programs"]
    controls=[("c52d113a4b5d436bda4b66a742a86fd1769a67a9","0.2.1",16,67),
              ("232c2d033b4c306397c104fb70a486a2688eff36","0.5.0",22,82)]
    for row,(rev,version,n,total) in zip(report["baselines"],controls,strict=True):
        files=row["files"]
        require(row["commit"]==rev and row["compiler"]=="RillASM "+version and
                len(files)==n and sum(r["functions"] for r in files.values())==total,version+" migration")
        for path,entry in files.items():
            require(len(bytes.fromhex(entry["source"]))==len(bytes.fromhex(entry["header"]))==32,path)
            if version=="0.5.0" and path in reference_files:
                reference=reference_files[path]
                require(entry["source"]==reference["counts"]["authored"]["sha256"] and
                        entry["header"]==reference["header"],path+" migration")


def verify_standalone():
    release=read("releases/0.9.0")
    manifest=release["manifest"]
    freeze=read("replay/freeze")
    answers=read("replay/answers")
    scores=read("replay/scores")
    cost=read("replay/cost")
    require(freeze["commit"]==manifest["commit"] and freeze["limit"]==8 and
            freeze["public"]==6 and len(freeze["fixtures"])==32,"standalone assignment")
    require(freeze["authors"]==list(answers)==list(scores)==["one","two","three"],"standalone authors")
    for path in ("trial.py","instructions.txt"):
        require(digest(BENCH/"replay"/path)==freeze["files"][path],path)
    def fingerprint(s):
        return hashlib.sha256(s.encode()).hexdigest()
    require(fingerprint(json.dumps(manifest,sort_keys=True,indent=2)+"\n")==freeze["files"]["MANIFEST.json"],
            "frozen package")
    targets=["x86-64","portable","dispatch","aarch64"]
    require(set(freeze["controls"])=={"first","order","equal","reset"},"standalone controls")
    for error,failed in freeze["controls"].items():
        require(set(failed)==set(targets) and all(any(6<=i<32 for i in ids) for ids in failed.values()),
                error+" hidden controls")
    for key,events in answers.items():
        calls=[e["args"][0] for e in events]
        require(len(events)==4 and calls[0]=="open" and set(calls[1:3])=={"check","symbols"} and
                calls[-1]=="test" and scores[key]["calls"]==calls[1:],key+" sequence")
        require(all(e["status"]==int(e["args"][0]=="check") and e["elapsed_ms"]>=e["ms"]>0
                    for e in events),key+" command status")
        skill=events[0]["output"].split("\nRepair and extend",1)[0]
        require(fingerprint(skill)==manifest["files"]["skills/rillasm/SKILL.md"],key+" installed skill")
        response={e["args"][0]:json.loads(e["output"]) for e in events[1:]}
        require(response["check"]["error"]["code"]=="E_ARITY" and
                response["symbols"]["symbols"]["update.step"]["order"]==["z","x","a"] and
                response["test"]==dict(schema=1,ok=True,passed=6),key+" public checks")
        require(scores[key]["scores"]==[dict(sha256=fingerprint(events[-1]["source"]),
                failures={t:[] for t in targets})],key+" all routes")
    for enc in ("cl100k_base","o200k_base"):
        row=cost[enc]
        require(set(row["authors"])==set(answers) and row["correct"]==3 and
                row["total"]==sum(a["total"] for a in row["authors"].values()) and
                row["per_correct"]==row["total"]/3,enc+" repair cost")
        for key,a in row["authors"].items():
            require(a["total"]==sum(a["parts"].values()) and a["first"] and a["final"] and
                    a["elapsed_ms"]==answers[key][-1]["elapsed_ms"],key+" repair cost")
    assembly=read("replay/drafts")
    require(set(assembly)==set(targets) and all(len(bytes.fromhex(h))==32 for h in assembly.values()),
            "standalone drafts")
    tests=(BENCH/"replay/suite.txt").read_text().splitlines()
    require(len({t for t in tests if t.endswith(" ... ok")})==124 and tests[-1]=="OK",
            "installed regression suite")
    history=read("replay/history")
    probes=read("replay/probes")
    require(history["compiler"]==probes["version"]=="RillASM 0.9.0","standalone compiler")
    routes=targets+["native","avx2"]
    libraries=set(routes+["direct-1","direct-2","direct-4","direct-8","gcc-avx2"])
    controls=read("candidate/migration")["baselines"]
    for row,(rev,n,count) in zip(history["runs"],[(controls[0]["commit"],16,14),
            (controls[1]["commit"],24,19),(manifest["commit"],25,19)],strict=True):
        require(row["revision"]==rev and len(row["sources"])==n and len(row["cases"])==count and
                all(x["passed"]==routes and x["name"] in row["sources"] for x in row["cases"]),rev)
        require(set(row["libraries"])==libraries and row["libraries"]==history["runs"][0]["libraries"]
                and row["abi"]==(routes if n==25 else []),rev+" C callers")
        game=row["game"]
        require(game["sdl_dummy"]=="passed" and
                game["video"]=="afde50d4ff04b858fdb97b03d64177b74f11a364e545a4a1487811f5353dfc3d" and
                game["snapshot"]=="8d4b34557bcf542c493ce622a9292dd6fd8ecbf3ceeebe645060c796b79cd479" and
                game["x86-64"]==game["aarch64"]==dict(frames=672,
                sha256="29630e9f9d499e71682356a7c0a0edf642f018299307901643b66e80a84c2e7c"),rev+" graphics")
    for control,row in zip(controls,history["runs"][:2],strict=True):
        require(all(row["sources"][name]==info["source"] for name,info in control["files"].items()),
                control["commit"]+" historical files")
    require(history["runs"][2]["sources"]=={k:v for k,v in manifest["files"].items() if k.endswith(".rill")},
            "installed corpus")
    for name,h in probes["files"].items():
        require(h==digest(BENCH/"replay"/name),name)
    require(set(probes["routes"])==libraries and all(r["pairs"]==4096 and r["local"]==1 for
            r in probes["routes"].values()),"pipeline forwarding")
    require(sorted(probes["failures"].values())==sorted(["E_LIFETIME"]*7+["E_UNKNOWN"]*2+
            ["E_ASSIGN","E_SHADOW"]),"borrow rejection")
    for name,n in (("records",1792),("vectors",424000)):
        require(probes[name]["bytes"]==n and probes[name]["passed"]==routes,name+" oracle")


def verify_stable():
    import runpy
    replay=runpy.run_path(str(BENCH/"stable/receipt.py"))["receipt"]()
    require(replay==read("stable/receipt"),"stable replay hashes")
    matrix=read("stable/conformance")
    require(matrix==dict(read("candidate/conformance"),version="RillASM 1.0.0"),"stable matrix")
    verify_distribution("1.0.1","edb56d8f18744fa256e0a0113fff9b46c7b309f3",
            "dd770650cb79cef0d6c2f6c7f49c67e849fa72d09636adf58dd0dd328cec9133",
            75,368640,dict(matrix,version="RillASM 1.0.1"))
    files=read("releases/1.0.1")["manifest"]["files"]
    for name in ("LICENSE","NOTICE"):
        require(files[name]==files["skills/rillasm/"+name],name+" in standalone skill")
    require(digest(BENCH/"releases/1.0.1.json")==
            "343c98c17d3085278dc4de067e7253f1be50519927860917942750509accc206",
            "public release receipt and file hashes")
    verify_distribution("1.0.0",replay["commit"],
            "45fa4b4f6e67dfadc45a475d8af176a32444f5813bb0ead26028e90f0622ac9c",
            67,327680,matrix)
    require(digest(BENCH/"releases/1.0.0.json")==
            "d4747bcfa1e453e33f988d3550973d837b9f97e80c54d05a11376ad839d0f010",
            "stable release receipt and file hashes")
    suite=(BENCH/"stable/suite.txt").read_text().splitlines()
    require(suite[:124]==(BENCH/"replay/suite.txt").read_text().splitlines()[:124]
            and len(suite)==129 and suite[-1]=="OK" and suite[-3].startswith("Ran 124 tests in "),
            "stable regression suite")


def verify_efficiency():
    base=read("efficiency/baseline")
    short=read("efficiency/compact")
    manifest=read("releases/1.0.1")["manifest"]["files"]
    require(base["skill_sha256"]==manifest["skills/rillasm/SKILL.md"] and
            short["skill_sha256"]==digest(BENCH/"efficiency/entry.md"),"entry cards")
    for enc,expected in (("o200k_base",1697),("cl100k_base",1722)):
        original=read("replay/cost")[enc]
        for report,compact in ((base,False),(short,True)):
            row=report[enc]
            require(report["compact"] is compact and report["checks"]==384 and
                    set(row["authors"])==set(original["authors"]),enc+" archived repairs")
            total=0
            for key,parts in row["authors"].items():
                before=original["authors"][key]
                require(parts["source"]==before["parts"]["edits"] and
                        (compact or sum(parts.values())==before["total"]),key+" fixed draft")
                total+=sum(parts.values())
            require(total==(expected if compact else original["total"]) and
                    row["per_correct"]==total/3,enc+" replay totals")


    edits=read("efficiency/edits")
    checks=edits["checks"]
    expected={f"{kind}/{author}a/{i}":n for author in "123" for kind,ids,n in
              (("ten",(1,2,5,6,7,8,9,10),21),("repair",(1,2),28)) for i in ids}
    require(checks.keys()==expected.keys(),"edit coverage")
    for key,pair in checks.items():
        require(set(pair)=={"aarch64","x86-64"} and all(
            item["passed"]==expected[key] and len(bytes.fromhex(item["assembly"]))==32
            for item in pair.values()),key+" edit results")
    for enc,total,payload,delta in (("o200k_base",1254,1026,333),("cl100k_base",1256,1028,322)):
        require(edits[enc]==dict(ten=dict(events=24,full=total,payload=payload,inspect=660,apply=648),
            repair=dict(events=6,full=493,payload=delta,inspect=228,apply=162)),enc+" edit costs")


def verify_transfer():
    freeze=read("transfer/freeze")
    require(freeze["instructions"]==digest(BENCH/"transfer/instructions.txt"),"transfer protocol")
    require(len(freeze["fixtures"])==4 and len(freeze["assembly"])==8 and
            len(freeze["mutants"])==4 and all(all(t["hidden"] for t in entry.values())
            for entry in freeze["mutants"].values()),"transfer controls")
    modes=("base","short","rust","go")
    assignment={i+j:m for i in "123" for j,m in zip("abcd",modes)}
    require(digest(ROOT/"skills/rillasm/SHORT.md")==digest(BENCH/"transfer/card.md"),"short profile")
    forms=read("transfer/forms")
    for group,totals in (("apps",[14153,13330,12611,11646,11810]),("astra",[851,910,847,711,729]),
                         ("sol",[921,937,878,747,766])):
        rows=forms[group]
        require([sum(r["forms"][m]["o200k_base"] for r in rows.values()) for m in
                 ("authored","compact","inline","ascii","han")]==totals,"syntax "+group)
        for key,row in rows.items():
            require(set(row["checks"])=={"header","x86-64","dispatch" if key=="skylark" else "aarch64"},
                    key+" form checks")
            if group=="apps":
                require(digest(ROOT/f"apps/{key}.rill")==row["forms"]["authored"]["sha256"],key+" source")
    tuned=read("transfer/tuned")
    require(tuned["tokens"]["o200k_base"]==[56,94,65,63,46,84,52,50],"tuned tokens")
    for row in tuned["results"]:
        i=str(row["task"])
        require(row["programs"]["tuned"]["source"]==digest(BENCH/f"transfer/tuned/{i}.rill")
                and all(p["passed"]==54 for p in row["programs"].values()),i+" variants")
        for t in row["times"]:
            require(all(len(s)==15 and median(s)==t["median_ms"][k] for k,s in t["samples_ms"].items()),
                    i+" tuned times")
    startup=read("transfer/startup")
    for action in ("build","check"):
        for mode in ("base","short","warm"):
            values=[t for row in startup["results"] for t in row[action][mode]]
            require(len(values)==32 and median(values)==startup[action]["median_ms"][mode],"startup "+mode)
    for label,totals in (("astra",[9737,2169,2095,1734]),("sol",[11007,2248,2220,2015])):
        folder="transfer/"+label+"/"
        raw,scores,metrics=[read(folder+f) for f in ("answers","scores","metrics")]
        require(raw.keys()==scores.keys()==metrics["outcome"].keys()==assignment.keys(),label)
        finals={str(i):{} for i in range(1,5)}
        for k,m in assignment.items():
            packet=raw[k][0]["packet"]
            require(hashlib.sha256(packet.encode()).hexdigest()==freeze["packets"][m],k+" packet")
            events=[e for e in raw[k] if e["cmd"]=="./put"]
            require(len(events)==len(scores[k])==4+(k=="1a") and raw[k][-1]["brief"]=="done\n",k+" drafts")
            for e,result in zip(events,scores[k]):
                targets={"x86-64","aarch64"} if m in modes[:2] else {"x86-64"}
                require(e["valid"] and result["task"]==e["task"] and result["source"]==
                        hashlib.sha256(e["source"].encode()).hexdigest() and
                        result["results"].keys()==targets,k+" identity")
                good=all(r=={"public":"","hidden":"","speed":""} for r in result["results"].values())
                require(result["passed"]==good==e["public"],k+" score")
                if good:
                    finals[str(e["task"])][k]=result["source"]
            require(all(metrics["outcome"][k]["last"]),k+" final")
        for enc in ("o200k_base","cl100k_base"):
            authors=metrics[enc]["authors"]
            for i,m in enumerate(modes):
                group=metrics[enc]["groups"][m]
                keys=[k for k in assignment if assignment[k]==m]
                total=sum(authors[k]["total"] for k in keys)
                require(total==sum(sum(authors[k]["parts"].values()) for k in keys)==group["total"]
                        and (enc!="o200k_base" or total==totals[i]) and group["first"]==12-(i==0)
                        and group["final"]==12 and group["per_correct"]==total/12 and
                        group["final_source"]==sum(sum(authors[k]["final"]) for k in keys),label+" "+m)
        for run in ("timing","repeat"):
            report=read(folder+run)
            require([r["task"] for r in report["results"]]==[1,2,3,4],folder+run)
            for row in report["results"]:
                i=str(row["task"])
                expected=dict(finals[i])
                for m in modes[:2]:
                    expected["control-"+m]=freeze["references"][m+i]
                rt=row["runtime"]
                require(row["sources"]==expected and [rt["input"],rt["output"]]==
                        freeze["fixtures"][i]["speed"][0],folder+i)
                for k in expected:
                    require(len(rt["samples_ms"][k])==11 and len(row["build_ms"][k])==5 and
                            len(row["rss_kib"][k])==3 and rt["median_ms"][k]==median(rt["samples_ms"][k]),
                            folder+k)
                for m,group in row["groups"].items():
                    keys=[k for k in expected if assignment.get(k,k)==m]
                    require(group==dict(build_ms=median(median(row["build_ms"][k]) for k in keys),
                         runtime_ms=median(rt["median_ms"][k] for k in keys),
                         rss_kib=median(median(row["rss_kib"][k]) for k in keys),
                         text=median(report["linked_text"][i+"/"+k] for k in keys)),folder+m)


def verify_blueprints(followup=False):
    base="blueprints/"+("followup/" if followup else "")
    freeze=read(base+"freeze")
    if followup:
        original=read("blueprints/freeze")
        for field in ("fixtures","assembly","mutants","instructions"):
            require(freeze[field]==original[field],"matched repair "+field)
    require(digest(BENCH/"blueprints/instructions.txt")==freeze["instructions"]
            and len(freeze["assembly"])==4 and len(freeze["mutants"])==4
            and all(all(t["hidden"] for t in entry.values()) for entry in freeze["mutants"].values()),
            "blueprint controls")
    modes=("base","short","rust","go","method")
    totals_by_model={"astra":[2446,1946,1284,1206,1986],"sol":[2383,3040,1405,1569,1912]}
    if followup:
        modes=("short","method")
        totals_by_model={"astra":[1757,1926],"sol":[1659,1690]}
    assignment={i+j:m for i in "123" for j,m in zip("be" if followup else "abcde",modes,strict=True)}
    for label,totals in totals_by_model.items():
        folder=base+label+"/"
        raw,scores,metrics,timing=[read(folder+f) for f in ("answers","scores","metrics","timing")]
        require(raw.keys()==scores.keys()==metrics["outcome"].keys()==assignment.keys(),label)
        finals={1:{},2:{}}
        for key,m in assignment.items():
            first=raw[key][0]
            require(first==dict(freeze["starters"][m],elapsed_ms=first["elapsed_ms"]),key+" starter")
            events=[e for e in raw[key] if e["cmd"]=="./put"]
            failed=0
            for e,r in zip(events,scores[key],strict=True):
                require(r["source"]==hashlib.sha256(e["source"].encode()).hexdigest() and
                        r["task"]==e["task"] and e["valid"],key+" source")
                targets={"x86-64"} if m in ("rust","go") else {"x86-64","aarch64"}
                passed=all(t==dict(public="",hidden="",speed="") for t in r["results"].values())
                require(r["results"].keys()==targets and r["passed"]==passed==e["public"],key+" status")
                if passed:
                    finals[r["task"]][key]=r["source"]
                else:
                    failed+=1
            require(failed==({} if followup or label=="astra" else
                    {"1b":2,"2b":1,"3b":2,"3e":1}).get(key,0),key+" failed drafts")
        for enc in ("o200k_base","cl100k_base"):
            authors=metrics[enc]["authors"]
            for i,m in enumerate(modes):
                group=metrics[enc]["groups"][m]
                keys=[k for k in assignment if assignment[k]==m]
                total=sum(authors[k]["total"] for k in keys)
                first=6 if followup or label=="astra" else [6,3,6,6,5][i]
                require(total==sum(sum(authors[k]["parts"].values()) for k in keys)==group["total"]
                        and (enc!="o200k_base" or total==totals[i]) and group["first"]==first
                        and group["final"]==6 and group["chains"]==3 and group["per_correct"]==total/6
                        and group["final_source"]==sum(sum(authors[k]["final"]) for k in keys),label+" "+m)
        require([r["task"] for r in timing["results"]]==[1,2],folder+" timing")
        for r in timing["results"]:
            i=r["task"]
            sources=finals[i]
            require(sources.keys()==assignment.keys(),folder+" finalists")
            for m in ("base","short"):
                sources["control-"+m]=(original if followup else freeze)["references"][m+str(i)]
            rt=r["runtime"]
            require(r["sources"]==sources and [rt["input"],rt["output"]]==
                    freeze["fixtures"][str(i)]["speed"][0],folder+" timing inputs")
            for k in sources:
                require(len(rt["samples_ms"][k])==11 and len(r["build_ms"][k])==5 and
                        len(r["rss_kib"][k])==3 and rt["median_ms"][k]==median(rt["samples_ms"][k]),folder+k)
            for m,g in r["groups"].items():
                keys=[k for k in sources if assignment.get(k,k)==m]
                require(g["build_ms"]==median(median(r["build_ms"][k]) for k in keys) and
                        g["runtime_ms"]==median(rt["median_ms"][k] for k in keys),folder+m)


def verify_release_11():
    import runpy
    revision="302f3dc9f9ee5cb8161bd68920822dc109b7922a"
    verify_distribution("1.1.0",revision,
            "fcf269b52158ba74a321c035cfd92dc603c023d01729a2ee9974d85073328f7f",
            78,389120,dict(read("stable/conformance"),version="RillASM 1.1.0"))
    require(digest(BENCH/"releases/1.1.0.json")==
            "7a8c8b1e51452a621a70fcfb7e8dd5aa9d01b4ceb444243e4781b6a240a3a4a1",
            "1.1 release receipt and file hashes")
    receipt=runpy.run_path(str(BENCH/"stable/receipt.py"))["receipt"]
    require(receipt(None,revision,"1.1.0")==read("releases/1.1/replay"),"1.1 installed replay")
    suite=(BENCH/"releases/1.1/suite.txt").read_text().splitlines()
    require(len(suite)==152 and all(x.endswith(" ... ok") for x in suite[:147])
            and suite[-1]=="OK" and suite[-3].startswith("Ran 147 tests in "),"1.1 regression")
    for run in ("1","2"):
        startup=read("releases/1.1/startup-"+run)
        for action in ("build","check"):
            for mode in ("base","short","warm"):
                values=[t for row in startup["results"] for t in row[action][mode]]
                require(len(values)==32 and median(values)==startup[action]["median_ms"][mode],"1.1 "+mode)
        for row,old in zip(startup["results"],read("transfer/startup")["results"],strict=True):
            require(all(row[k]==old[k] for k in ("task","source","output","binary")),"1.1 CLI identity")
        control=read("releases/1.1/controls-"+run)
        for row,old in zip(control["results"],read("blueprints/controls")["results"],strict=True):
            rt=row["runtime"]
            require(all(row[k]==old[k] for k in ("task","source","binary")) and
                    all(rt[k]==old["runtime"][k] for k in ("input","output","bytes","status")),"1.1 repair identity")
            for mode in ("base","short"):
                require(len(row["build_ms"][mode])==15 and len(rt["samples_ms"][mode])==31 and
                        median(rt["samples_ms"][mode])==rt["median_ms"][mode],"1.1 repair timings")


def verify_strategy():
    budget=read("strategy/budget")
    forms=read("transfer/forms")
    for enc in ("o200k_base","cl100k_base"):
        data=budget[enc]
        for model in ("astra","sol"):
            stats=read("transfer/"+model+"/metrics")[enc]
            def parts(letter):
                rows=[r["parts"] for k,r in stats["authors"].items() if k.endswith(letter)]
                return {k:sum(r[k] for r in rows) for k in rows[0]}
            r,g=parts("b"),parts("d")
            go=sum(g.values())
            rust=stats["groups"]["rust"]["total"]
            limit=min(go,rust)*7//10
            other=sum(r.values())-r["payload"]
            parity=go-g["payload"]
            ascii_cost=other+sum(row["forms"]["ascii"][enc] for row in forms[model].values())
            saved=3*(data["card"]-data["tiny"])
            require(data[model]==dict(total=sum(r.values()),go=go,rust=rust,target=limit,
                    submitted=r["payload"],other=other,go_other=parity,submitted_budget_at_parity=limit-parity,
                    extra_cut=r["payload"]+parity-limit,tiny_only=sum(r.values())-saved,
                    ascii_only=ascii_cost,tiny_plus_ascii=ascii_cost-saved,
                    optimistic_sketch=parity-g["packet"]+3*(data["sketch_packet"]+sum(data["programs"]))),
                    "planning scenarios "+model+enc)
    frozen=read("strategy/words-1")
    for name in ("pilot-1","pilot-2","pilot-verify","words-1","words-2","words-verify"):
        report=read("strategy/"+name)
        keys={k for k in frozen["linked_text"] if not name.startswith("pilot") or not k.endswith("_checked")}
        require(len(keys)==(4 if name.startswith("pilot") else 6) and report["cases_per_binary"]==76
                and report["linked_text"]=={k:frozen["linked_text"][k] for k in keys},name+" coverage")
        for arch in ("x86-64","armv8-a"):
            programs=report["targets"][arch]["programs"]
            reference=frozen["targets"][arch]["programs"]
            require(programs=={k:reference[k] for k in keys},name+" assembly")
            for loop in ("current","adjacent"):
                checked=reference[loop+"_checked"]
                require(checked["asm"]==reference[loop+"_proven"]["asm"] and
                        bool(checked["vectorized"])==(loop=="adjacent") and not reference[loop]["vectorized"],
                        name+" vectorization")
        for row,old in zip(report["results"],frozen["results"],strict=True):
            require(all(row[k]==old[k] for k in ("name","input","output","bytes")) and row["status"]==0
                    and row["samples_ms"].keys()==keys,name+" fixtures")
            for k,values in row["samples_ms"].items():
                mid=median(values)
                require(len(values)==21 and mid==row["median_ms"][k] and
                        median(abs(x-mid) for x in values)==row["mad_ms"][k],name+" timing")


def verify_notation():
    report=read("notation/result")
    archive=read("lanes/results")["assembly"]
    require(digest(BENCH/"notation/result.json")==
            "f49c81622fa85ef7cea67726f341d73a8afb7a530f7266b67b4eafe787992dff","notation snapshot")
    require(len(report["sources"])==11 and len(report["names"])==6 and len(report["routes"])==5,
            "notation coverage")
    for route,data in report["routes"].items():
        name={"x86":"baseline","avx":"gcc"}.get(route,route)
        require(data["assembly"]==archive[name]["kernel"] and data["oracle"]=="18576 correct calls",
                "notation "+route)
    for rows in report["tokens"].values():
        require(rows.keys()==report["sources"].keys() and all(
                len(r["lines"])==len(r["isolated_expressions"])==6 and sum(r["lines"])==r["module"]
                for r in rows.values()),"notation token counts")


def verify_syntax():
    """Catch missing trials, altered cards, substituted successes and stale totals offline."""
    folder=BENCH/"syntax"
    def sha(text):
        return hashlib.sha256(text.encode()).hexdigest()
    for f,h in read("syntax/archive").items():
        require(digest(folder/f)==h,"syntax archive "+f)
    freeze=read("syntax/freeze")
    for f,h in freeze["hashes"].items():
        require(digest(folder/f)==h,f)
    for name,count,attempts,first,final in [
            ("A",42,41,287,287),("B",18,18,126,126),
            ("edits",24,32,151,156),("guided",24,24,168,168)]:
        edit=name in ("edits","guided")
        data=read("syntax/"+name+("/answers" if edit else ""))
        metrics=read("syntax/"+name+("/metrics" if edit else "-metrics"))
        require(len(data)==count and sum(len(r["events"]) for r in data.values())==attempts,name)
        if edit:
            manifest=read("syntax/"+name+"/freeze")
            for f,h in manifest["files"].items():
                require(digest(folder/name/f)==h,f)
        for k,r in data.items():
            events=r["events"]
            if name!="B":
                assignment=manifest["slots"] if edit else freeze["assignment"]
                cards=manifest["cards"] if edit else freeze["packets"]
                require(all(r[f]==v for f,v in assignment[k].items()),k+" assignment")
                require(sha("".join(r["packet"].values()))==cards[k],k+" card")
            require((not events)==(k in ("01","124")) and len(events)<=2,k+" coverage")
            if len(events)==2:
                require(events[0]["reply"]!="ok\n",k+" retry")
            for e in events:
                score=e["score"]
                routes=score["routes"]
                require(set(routes)=={"x86","direct","arm"} and len(score["errors"])==7,k+" routes")
                require(score["ok"]==[not err and all(t["passed"][i]=="1" for t in routes.values())
                    for i,err in enumerate(score["errors"])],k+" native")
                if not edit:
                    require(sha(e["payload"])==score["source"],k+" draft")
        for m in metrics.values():
            authors=m["authors"]
            require(authors.keys()==data.keys(),name+" authors")
            for k,a in authors.items():
                events=data[k]["events"]
                require(a["total"]==sum(a["parts"].values()) and a["attempts"]==len(events),k+" cost")
                for i,label in [(0,"first"),(-1,"final")]:
                    correct=sum(events[i]["score"]["ok"]) if events else 0
                    require(a[label]==correct and a[label+"_packet"]==(correct==7),k+" success")
            for key,group in m["groups"].items():
                rows=[authors[k] for k,r in data.items() if key==r["model"]+"-"+r["mode"]]
                require(len(rows)==3 and all(group[f]==sum(a[f] for a in rows) for f in
                    ("first","final","first_packet","final_packet","total","attempts")),key)
                require(group["per_correct"]==group["total"]/group["final"],key+" ratio")
            require(sum(a["first"] for a in authors.values())==first and
                    sum(a["final"] for a in authors.values())==final,name+" outcomes")
    a=read("syntax/A")
    for k,b in read("syntax/B").items():
        peer,=[v for v in a.values() if v["mode"]==b["mode"] and v["model"]!=b["model"]
               and v["block"]==b["block"]]
        require(bool(peer["events"])==(k!="53"),k+" fallback")
        if peer["events"]:
            require(b["packet"]["starter"]=="Starter\n"+peer["events"][-1]["payload"],k+" handoff")
    study=read("syntax/modules/freeze")
    require(digest(folder/"modules/study.py")==study["script"],"module script")
    scores=read("syntax/modules/scores")
    answers=read("syntax/modules/answers")
    require(len(scores)==12 and scores.keys()==answers.keys()==study["assign"].keys(),"modules")
    for k,(result,) in scores.items():
        require(result["passed"] and sha(answers[k][0]["raw"])==result["source"] and
                all(not x[case] for x in result["results"].values()
                    for case in ("public","hidden","probe")),k+" dependency")
    apps=read("syntax/apps/apps")
    require(len(apps["assembly"])==11 and set(apps["cost"])==set(apps["assembly"])|{"heatmap/main","heatmap/view"},"syntax apps")
    for enc,totals in apps["totals"].items():
        require(len(totals)==10 and all(n==sum(apps["cost"][app][m][enc] for app in apps["assembly"])
                for m,n in totals.items()),"app costs "+enc)
    timings=read("syntax/timing/result")
    require(len(timings["series"])==2 and sum(len(g["slots"]) for g in timings["groups"].values())==59,
            "syntax timing coverage")
    for series in timings["series"].values():
        require(len(series)==8,"distinct native outputs")
        for key,row in series.items():
            for field in ("build_ms","batch_ns_per_lane","skew_ns_per_lane"):
                values=row[field]["samples"]
                mid=median(values)
                require(len(values)==11 and min(values)>0 and mid==row[field]["median"] and
                        median(abs(x-mid) for x in values)==row[field]["mad"],key+" "+field)


def verify_compact_kernels():
    """Compare the opt-in frontend to frozen submissions and both demo timing runs."""
    archive=read("compact/archive")
    expected={}
    for cohort in ("A","edits/answers","guided/answers"):
        for slot,row in read("syntax/"+cohort).items():
            if row["mode"]=="ternary":
                event,=row["events"]
                score=event["score"]
                expected[slot]=(score["header"],{k:t["asm"] for k,t in score["routes"].items()})
    require(len(archive)==18 and archive.keys()==expected.keys(),"compact replay coverage")
    for slot,item in archive.items():
        require((item["header"],item["assembly"])==expected[slot],slot+" compact output")
    current=read("compact/result")
    for name,suffix in (("compact","rk"),("ordinary","rill")):
        path=BENCH/"compact"/("motion."+suffix)
        row=current["sources"][name]
        require(row["source"]==digest(path) and row["bytes"]==path.stat().st_size,"motion "+name)
        require(row["tokens"]==dict(o200k_base=32,cl100k_base=31) if name=="compact"
                else row["tokens"]==dict(o200k_base=52,cl100k_base=52),"motion tokens "+name)
    routes=current["checks"]["routes"]
    require(set(routes)=={"x86","direct","arm"} and all(
        r["verdict"]=="4320 changed pixels, 793 oracle cases passed" for r in routes.values()),"motion oracle")
    for report in (read("compact/before"), current, read("basics/startup-before"), read("basics/startup")):
        require(report["checks"]==current["checks"] and report["sources"]==current["sources"],
                "motion paired code")
        require(set(report["series"])=={"711","2204"},"motion series")
        for series in report["series"].values():
            for field,keys in (("frame_us",{"x86","direct"}),
                    ("build_ms",{t+"-"+f for t in ("direct","x86") for f in ("ordinary","compact")})):
                require(set(series[field])==keys,"motion "+field)
                for k,v in series[field].items():
                    xs=v["samples"]
                    mid=median(xs)
                    require(len(xs)==11 and min(xs)>0 and mid==v["median"] and
                            median(abs(x-mid) for x in xs)==v["mad"],k+" motion samples")


def verify_teaching():
    locked=read("teaching/freeze")
    answers=read("teaching/answers")
    costs=read("teaching/metrics")
    require(len(answers)==24 and locked["assign"].keys()==answers.keys(),"teaching assignments")
    for mode in ("ordinary","compact"):
        key="bench/teaching/ordinary.md" if mode=="ordinary" else "skills/rill-k/SKILL.md"
        require(digest(BENCH/"teaching"/(mode+".md"))==locked["files"][key],mode+" frozen guide")
    for k,row in answers.items():
        spec=locked["assign"][k]
        require(all(row[key]==value for key,value in spec.items()),k+" teaching assignment")
        packet=row["packet"]
        card="".join(packet[field] for field in ("skill","brief","protocol"))
        require(hashlib.sha256(card.encode()).hexdigest()==locked["cards"][k],k+" teaching card")
        if row["mode"]=="compact-lite":
            require(packet["skill"]==(ROOT/"skills/rill-k/SHORT.md").read_text(),"short guide")
        attempts=row["events"]
        require(len(attempts)==(2 if k=="03" else 1),k+" teaching attempts")
        for i,event in enumerate(attempts):
            score=event["score"]
            require(score["ok"]==[not (k=="03" and i==0 and j==3) for j in range(7)],
                    k+" teaching correctness")
            require(set(score["routes"])=={"x86","direct","arm"} and
                    all(t["passed"]=="1111111" for t in score["routes"].values()),k+" caller")
        for enc,report in costs.items():
            author=report["authors"][k]
            require(author["first"]==sum(attempts[0]["score"]["ok"]) and author["final"]==7
                    and author["attempts"]==len(attempts) and author["total"]==sum(author["parts"].values())
                    and author["parts"]["skill"]==locked["tokens"][enc][row["mode"]]["whole"],
                    k+" teaching tokens "+enc)
    for enc,report in costs.items():
        for key,g in report["groups"].items():
            rows=[r for r in report["authors"].values() if r["model"]+"-"+r["mode"]==key]
            require(len(rows)==3 and all(g[f]==sum(r[f] for r in rows) for f in
                    ("first","final","attempts","total","first_packet","final_packet"))
                    and g["per_correct"]==g["total"]/g["final"],key+" group "+enc)


def verify_basics():
    matrix=read("basics/result")
    typed=read("basics/typed/result")
    require((matrix["binary_pairs"],matrix["selects"],matrix["rejected_chains"])==(392,92,36)
            and matrix["kernels"]==2*(392+92),"u32 operator matrix")
    require(typed["types"]==["u8","u16","u32","u64","f32","f64"] and typed["kernels"]==13,
            "typed coverage")
    for field,name in (("compact","lanes.rk"),("ordinary","lanes.rill")):
        require(digest(BENCH/"basics/typed"/name)==typed[field],name+" typed source")
    for report,routes,expected in ((matrix,{"baseline","direct","arm"},331056),
            (typed,{"x86-64","portable","avx2","aarch64"},2184)):
        cases=report["blocks"] if "blocks" in report else len(report["thresholds"])
        require(report["kernels"]*len(report["lengths"])*cases==expected and
                set(report["routes"])==routes and all(r["calls"]==expected
                for r in report["routes"].values()),"kernel caller counts")
    frozen=read("basics/skill/freeze")
    mixed=read("basics/skill/results")
    for path,h in frozen["files"].items():
        if path.startswith("bench/") or path.startswith("skills/"):
            require(digest(ROOT/path)==h,path)
    require(len(mixed)==6 and {k:r["model"] for k,r in mixed.items()}==frozen["models"],
            "mixed skill assignments")
    for k,row in mixed.items():
        require(len(row["source"].splitlines())==4 and row["source"].startswith("tax yx=y-5*x\n")
                and row["result"]==frozen["reference"] and set(row["result"])=={"x86-64","avx2","aarch64"}
                and all(r["passed"] for r in row["result"].values()),k+" mixed skill")
        for enc,n in (("o200k_base",128),("cl100k_base",127)):
            require(row["tokens"][enc]==dict(skill=n,source=65,visible=363),k+" mixed tokens "+enc)


def verify():
    verify_teaching()
    verify_basics()
    verify_compact_kernels()
    verify_syntax()
    verify_notation()
    verify_strategy()
    verify_release_11()
    verify_blueprints()
    verify_blueprints(True)
    verify_transfer()
    verify_efficiency()
    verify_stable()
    verify_standalone()
    verify_candidate()
    verify_distribution("0.9.0","821bf8d01cb9f3fe5ec1a6f711a3ed24494a40e1",
            "26fda77d0e07733dc785073f6d7292613e330786f2f0a2f1249c943840114f71",
            66,327680,read("candidate/conformance"))
    verify_distribution("0.5.0","9fe46659fb93c75a6c09396373ac66927c5d8cea",
            "f1322b0e7aaa17297b6d0efff377d1ebe0eede5948700b666f584d5e149b1384",
            62,317440,read("surface/conformance"))
    verify_surface()
    verify_repair()
    verify_rebuild("rebuild")
    verify_rebuild("guide")
    streams=read("streams/results")
    require(streams["source"]==digest(BENCH/"streams/sum.rill") and streams["control"]=="93d63a9",
            "stream comparison")
    require([r["bytes"] for r in streams["results"]]==[8193,16777216] and
            all(r["status"]==0 and set(r["samples_ms"])=={"before","current"} and
                all(len(v)==15 for v in r["samples_ms"].values()) for r in streams["results"]),"stream trials")
    verify_storage()
    verify_inference()
    verify_startup()
    verify_ten()
    sources=read("ledger")["apps"]
    jpeg=read("jpeg/tokens")
    require(sources["gray"]["current"]["sha256"]==digest(BENCH/"jpeg/baseline.rill")==jpeg["old"]["sha256"],"gray baseline")
    timing=read("jpeg/timing")
    for stage,h in timing["sources"].items():
        require(h==jpeg[stage]["sha256"],"gray "+stage)
        require(median(timing["build_ms"][stage])==timing["median_build_ms"][stage],"gray build "+stage)
    require(jpeg["peek_old"]["assembly"]==jpeg["peek_endian"]["assembly"],"gray lookahead")
    historical={r["name"][5:]:(r["input"],r["output"]) for r in read("more")["results"] if r["name"].startswith("gray/")}
    actual={r["name"]:(r["input"],r["output"]) for r in timing["results"]}
    require(len(historical)==6 and historical.items()<=actual.items(),"gray paired images")
    sky=read("sky/tokens")
    require(sources["skylark"]["current"]["sha256"]==digest(BENCH/"sky/baseline.rill")==sky["old"]["sha256"],"Skylark original")
    require(sky["old"]["assembly"]==sky["decimal"]["assembly"],"Skylark numeric spelling")
    for run in ("inline","timing","repeat"):
        data=read("sky/"+run)
        require(data["video_sha256"]==read("race")["game"]["replay_sha256"],"Skylark video")
        for stage in ("old","loop","current"):
            require(data["sources"][stage]==sky[stage]["sha256"],("Skylark",stage))
            for metric,vals in [("build_ms",data["build_ms"][stage]),*data["times"][stage].items()]:
                v=vals["samples"]
                m=median(v)
                require(len(v)==(7 if metric=="build_ms" else 15) and min(v)>0 and vals["median"]==m
                        and median(abs(x-m) for x in v)==vals["mad"],("Skylark",run,stage,metric))
    check=read("sky/check")
    require(check["bench"]["bytes"]==1200*480*270*4 and check["bench"]["frames"]==1200
            and check["bench"]["sha256"]=="1e6a0e0e1912728c2d81d43dc4e0f97262587124bb02bfbed7850dde97725d6c",
            "Skylark benchmark raster")
    states=check["states"]
    require(states["baseline"]==states["x86-64"]==states["aarch64"] and states["baseline"]["frames"]==672,
            "Skylark scripted states")
    stations=read("stations/tokens")
    require(sources["weather"]["current"]["sha256"]==stations["baseline"]["sha256"],"weather baseline")
    for stage,path in [("baseline",BENCH/"stations/baseline.rill"),("records",BENCH/"stations/records.rill"),
                       ("project",ROOT/"examples/projects/weather.rill")]:
        require(digest(path)==stations[stage]["sha256"],"weather "+stage)
    oracle=read("stations/check")
    require(oracle["x86-64"]==oracle["aarch64"]==dict(oracle=456,bad=44,reader_cases=121,
            reader_bytes=13124306,utf8=1365233),"station checks")
    for run in ("timing","repeat"):
        data=read("stations/"+run)
        require(data["sources"]=={k:v["sha256"] for k,v in stations.items()},"weather timing sources")
        for stage,values in data["build_ms"].items():
            require(len(values)==7 and median(values)==data["median_build_ms"][stage],"weather build "+stage)
        require({r["name"]:{k:r[k] for k in ("input","output")} for r in data["results"]}==oracle["fixtures"],
                "weather benchmark vs oracle")
        for r in data["results"]:
            require(set(r["samples_ms"])==set(stations) and all(len(v)==11 for v in r["samples_ms"].values()),
                    "weather trials")
    billion=read("stations/billion")
    require(billion["rows"]==10**9 and billion["sources"]==read("billion-current")["sources"],"1B controls")
    require(billion["rill_sources"]=={k:stations["current" if k=="portable" else k]["sha256"]
            for k in ("baseline","records","portable")},"1B RillASM")
    for folder in ("apps","examples"):
        for path in (ROOT/folder).glob("*.rill"):
            if folder=="examples" and path.stem not in sources: continue
            current={"gray":jpeg,"skylark":sky,"weather":stations}.get(path.stem) if folder=="apps" else None
            expected=(current or sources[path.stem])["current"]
            require(expected["sha256"]==digest(path),path.name)
    trials=read("blind/results")
    for tag in "abc":
        for rev,row in trials["checks"][tag].items():
            require(row["sha256"]==digest(BENCH/"blind"/tag/(rev+".rill")),tag+"/"+rev)
            require(row["total"]==111 and row["passed"]+len(row["failures"])==111,tag+"/"+rev)
    for name in ["streams/results","storage/check","contract/check","contract/inference-check","surface/check","releases/launcher","candidate/check","startup/build","startup/check","ten/timing","stable/ten","ten/repeat","stations/timing","stations/repeat","stations/billion","jpeg/timing","current","before-more","batched","more","million","billion","million-current","billion-current",
                 "race-first","race","peers","matched","blind/results"]:
        report=read(name)
        for row in [*report["results"],*report.get("builds",{}).values()]:
            for key,vals in row["samples_ms"].items():
                require(min(vals)>0 and median(vals)==row["median_ms"][key],(name,key))
                if "mad_ms" in row:
                    require(median(abs(x-median(vals)) for x in vals)==row["mad_ms"][key],(name,key,"MAD"))
        for key,row in report.get("clean_build_ms",{}).items():
            require(all(len(v)==5 and median(v)==row["median"][k] for k,v in row["samples"].items()),(name,key))
        if "kernels" in report:
            for row in report["kernels"]["results"]:
                for k,samples in row["samples_ns"].items():
                    require(abs(median(samples)-row["ns"][k])<1e-5,(name,row["kernel"],k))
    for before,after in [("portfolio","current"),("before-more","batched"),("batched","more"),
                         ("race-first","race"),("peers","matched")]:
        orig={r["name"]:(r["input"],r["output"]) for r in read(before)["results"]}
        for row in read(after)["results"]:
            require(orig[row["name"]]==(row["input"],row["output"]),(before,after,row["name"]))
    require(read("race-first")["game"]["replay_sha256"]==read("race")["game"]["replay_sha256"],"replay")
    print("Verified current sources, blind submissions, medians, dispersion and paired fixture hashes.")


if __name__=="__main__":
    verify()
