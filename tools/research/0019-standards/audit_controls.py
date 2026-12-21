#!/usr/bin/env python3
"""Heuristic scan of secure-development controls in a repository.

Usage:
  python3 tools/research/0019-standards/audit_controls.py --label P-A --root DIR
  python3 tools/research/0019-standards/audit_controls.py --label P-A --root DIR --out FILE

The output is an aggregate TSV: label, control, hits, status (YES/NO).
It is supporting material only: keyword presence is not proof; the research
document and matrix are manually verified against artifacts and gates.
No project names, paths or URLs are written to the output.
"""
import argparse
import os
import re

CONTROLS = {
    "governance_plan": r"PLAN\.md|TODO\.md|STATE\.md|план развития|план обучения",
    "roles_owner": r"роли|RACI|владелец процесса|security officer",
    "training_skills": r"skills/|скил|обучени|инструктаж",
    "training_records": r"уч[её]т обучения|записи обучения|запись обучения",
    "security_reqs": r"REQ-SEC|SEC-[A-Z]+-\d|SEC-\d",
    "threat_model": r"модель угроз|threat model",
    "attack_surface": r"поверхност[ьи] атаки|attack surface",
    "architecture": r"SPEC-A|архитектур|ADR-|ARCH-",
    "config_change": r"конфигурац|CHANGELOG|ChangeLog|CR/CCB|change request",
    "secure_coding": r"CODING-STANDARD|правила безопасного кодирования",
    "code_review": r"ревью кода|code review|независимое ревью|два ревьюер",
    "static_analysis": r"gosec|golangci-lint|semgrep|staticcheck",
    "secrets_scan": r"gitleaks|secret scan|скан секретов",
    "sca_cve": r"govulncheck|\bSCA\b|\bCVE\b|БДУ",
    "fuzz_dynamic": r"\bfuzz|фаззинг|go test -race|-race",
    "dast_pentest": r"\bDAST\b|пентест|penetration",
    "reproducible_build": r"воспроизводим|reproducib|SOURCE_DATE_EPOCH|-trimpath",
    "sbom": r"\bSBOM\b|CycloneDX|SPDX",
    "checksums_signing": r"CHECKSUMS|checksums\.sh|minisign|gpg --detach|cosign",
    "release_acceptance": r"чек-лист выпуска|release-checklist|приёмк|SPEC-Q|SPEC-M",
    "access_integrity": r"защищ[её]нные ветки|protected branch|CODEOWNERS|force-push",
    "build_env_security": r"изоляц\w* сред|сборочн\w* сред|build environment|MFA|многофактор",
    "vuln_response": r"SLA|CVSS|advisory|advisories|оповещен\w* уязвим",
    "operational_vuln_search": r"поиск уязвимостей|мониторинг CVE|БДУ|periodic.*scan|регулярн\w* проверк",
    "support_eol": r"срок поддержк|поддержка верси|вывод.*из эксплуатации|EOL|decommission",
    "internal_audit": r"внутренний аудит|internal-audit",
    "incident_capa": r"инцидент|\bCAPA\b",
    "metrics_improvement": r"метрик|уроки|ретроспектив|улучшени",
    "evidence_records": r"EVIDENCE|evidence|доказательств|протокол",
    "deidentification": r"обезличиван|анонимиз|de-identif|k-аноним|дифференциальн\w* приватн",
    "agent_security": r"prompt injection|prompt-injection|инъекц\w* промпт|permissions|approval|песочниц|sandbox",
}

SKIP_DIRS = {".git", "vendor", "node_modules", "build", "bin", "dist", "testdata"}
EXTS = {".md", ".txt", ".go", ".sh", ".py", ".yml", ".yaml", ".tsv", ".conf"}


def collect(root):
    texts = []
    for base, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            if os.path.splitext(name)[1].lower() not in EXTS:
                continue
            path = os.path.join(base, name)
            try:
                if os.path.getsize(path) > 2_000_000:
                    continue
                with open(path, encoding="utf-8", errors="ignore") as fh:
                    texts.append(fh.read())
            except OSError:
                continue
    return "\n".join(texts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--out")
    args = ap.parse_args()
    text = collect(args.root)
    rows = []
    for control, pattern in CONTROLS.items():
        hits = len(re.findall(pattern, text, re.IGNORECASE))
        rows.append((args.label, control, str(hits), "YES" if hits else "NO"))
    out = ["\t".join(("label", "control", "hits", "status"))]
    out.extend("\t".join(r) for r in rows)
    data = "\n".join(out) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(data)
        print(f"controls: {args.out} ({len(rows)} rows)")
    else:
        print(data, end="")


if __name__ == "__main__":
    main()
