"""Merenje interfejsa u Chrome-u, uz simulirane mrežne događaje i ACK odgovore.

Pokretanje: python -m tests.browser_review [putanja-do-chrome]
"""

import html
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from tests.support import QuizTestCase


STUB = """
<script>
const handlers = new Map();
const sentEvents = [];
function deliver(name, data = {}) { handlers.get(name)?.(data); }
const send = (name, data, callback, withError) => {
    sentEvents.push({name, data});
    if (callback) withError ? callback(null, {ok: true}) : callback({ok: true});
};
const fakeSocket = {
    connected: true,
    on: (name, handler) => handlers.set(name, handler),
    emit: (name, data, callback) => send(name, data, callback, false),
    timeout: () => ({ emit: (name, data, callback) => send(name, data, callback, true) }),
    io: { on: () => {} },
};
const io = () => fakeSocket;
const fetch = async () => ({ ok: true, json: async () => [] });
</script>
"""

PROBES = """
<script>
const visible = (doc, id) => Boolean(doc.getElementById(id)?.getClientRects().length);
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));

async function sample(frame) {
    const win = frame.contentWindow;
    const doc = frame.contentDocument;
    const role = frame.dataset.role;
    const viewport = [win.innerWidth, win.innerHeight];
    if (role === "igrac") {
        win.deliver("igra_pokrenuta", { igra_id: 2, tip_igre: "asocijacije" });
        win.deliver("asocijacije_glasanje_start");
        const cell = doc.querySelector("[data-polje=A1]");
        const { width, height } = cell.getBoundingClientRect();
        cell.click();
        const voteEmitted = win.eval("sentEvents.some(event => event.name === 'glas_za_polje')");
        win.deliver("polje_otvoreno", { otvorena_polja: [{ polje: "A1" }] });
        win.deliver("asocijacije_pogodjanje_start");
        doc.querySelector("[data-kolona=A]").click();
        const answer = doc.getElementById("odgovor-input");
        const answerForm = visible(doc, "odgovor-forma");
        const focusOnInput = doc.activeElement === answer;
        const hasNativeForm = Boolean(answer.form);
        const statusAnnouncesChanges = Boolean(doc.querySelector("#pogadjanje-status[aria-live], #pogadjanje-status[role=status]"));
        win.deliver("igra_zaustavljena", { igra_id: 2 });
        return {
            role, viewport, documentWidth: doc.documentElement.scrollWidth,
            voteCell: [Math.round(width), Math.round(height)], voteEmitted, answerForm,
            focusOnInput, hasNativeForm, statusAnnouncesChanges,
            guessingVisibleAfterGameStop: visible(doc, "pogodjanje-ui"),
        };
    }
    if (role === "monitor") {
        win.deliver("igra_pokrenuta", { tip_igre: "ko_zna_zna", naziv_runde: "Opšta kultura" });
        win.deliver("ko_zna_zna_pitanje", { tekst: "Kako se zove ".repeat(16).trim() + "?" });
        for (let i = 0; i < 4; i++) {
            win.deliver("ko_zna_zna_odgovor", { odgovor_index: i, odgovor: "Ovo je duži ponuđeni odgovor. ".repeat(4).trim() });
        }
        await wait(1000);
        const boxes = [...doc.querySelectorAll(".odgovor-box")];
        const lastAnswerBottom = Math.round(boxes.at(-1).getBoundingClientRect().bottom);
        for (const box of boxes) {
            box.textContent = "Ovo je duži ponuđeni odgovor. ".repeat(14).trim();
        }
        const stressAnswerBottom = Math.round(boxes.at(-1).getBoundingClientRect().bottom);
        const gameArea = doc.getElementById("ko-zna-zna-prikaz");
        const stressScrollable = gameArea.scrollHeight > gameArea.clientHeight
            && win.getComputedStyle(gameArea).overflowY === "auto";
        // Bodovi pa povratak na rundu.
        win.deliver("bodovna_tabela", { igraci: [{ime: "Ana", poeni: 10}] });
        win.deliver("prikazi_naziv_igre", { naziv_runde: "Opšta kultura" });
        await wait(310);
        return {
            role, viewport, lastAnswerBottom, stressAnswerBottom, stressScrollable,
            overflowY: win.getComputedStyle(doc.body).overflowY,
            tableVisibleAfterBack: visible(doc, "bodovna-tabela-prikaz"),
            gameVisibleAfterBack: visible(doc, "ko-zna-zna-prikaz"),
        };
    }
    const [kzz, asoc] = win.eval("kvizData");
    const game = doc.querySelector(".igra-nav-item");
    game.focus();
    const gameReceivesFocus = doc.activeElement === game;
    game.click();
    win.deliver("igra_pokrenuta", { igra_id: kzz.id, tip_igre: "ko_zna_zna", naziv_runde: kzz.naziv_runde });
    const roundTitle = doc.getElementById("kzz-naziv").textContent;
    const startEnabledBeforeQuestion = !doc.getElementById("btn-start").disabled;
    win.deliver("ko_zna_zna_pitanje", { pitanje_index: 0, tekst: "?" });
    win.deliver("ko_zna_zna_start", { pitanje_index: 0 });
    win.deliver("igrac_kliknuo", { igrac_id: 1, ime: "Ana", redosled: 1, status: "ceka" });
    win.deliver("igrac_kliknuo", { igrac_id: 2, ime: "Ivo", redosled: 2, status: "ceka" });
    const gradeButtons = doc.querySelectorAll("#buzzer-lista .btn-correct").length;
    win.deliver("igra_pokrenuta", { igra_id: asoc.id, tip_igre: "asocijacije", naziv_runde: asoc.naziv_runde });
    win.deliver("glasovi_update", { glasovi: { A1: 1, B1: 1 } });
    const tieOptions = [...doc.querySelectorAll("#glasovi-lista .btn-otvori")].map(b => b.textContent);
    const tieNoticeShown = Boolean(doc.querySelector("#glasovi-lista .izjednaceno"));
    win.deliver("polje_otvoreno", { polje: "A1", tekst: "Trag A1" });
    win.deliver("glasovi_update", { glasovi: {} });
    return {
        role, viewport, gameReceivesFocus, roundTitle, startEnabledBeforeQuestion, gradeButtons,
        tieOptions, tieNoticeShown,
        openActionsAfterOpening: doc.querySelectorAll("#glasovi-lista .btn-otvori").length,
        a1Disabled: [...doc.querySelectorAll("#polja-grid .polje-btn")][0].disabled,
    };
}

window.addEventListener("load", async () => {
    const result = document.getElementById("results");
    try {
        result.textContent = JSON.stringify(await Promise.all([...document.querySelectorAll("iframe")].map(sample)));
    } catch (error) {
        result.textContent = JSON.stringify({ error: error.stack });
    }
});
</script>
"""


def inline_assets(page, root):
    page = re.sub(r'<(?:script|link) [^>]*(?:https://)[^>]*>(?:</script>)?', "", page)
    # Pravi Socket.IO klijent zamenjuje STUB sa simuliranim događajima.
    page = re.sub(r'<script src="/static/js/vendor/[^"]+"></script>', "", page)
    page = re.sub(
        r'<link rel="stylesheet" href="/static/([^"]+)">',
        lambda match: "<style>" + (root / match[1]).read_text() + "</style>",
        page,
    )
    return re.sub(
        r'<script src="/static/([^"]+)"></script>',
        lambda match: STUB + "<script>" + (root / match[1]).read_text() + "</script>",
        page,
    )


def render_pages():
    case = QuizTestCase()
    case.setUpClass()
    try:
        case.setUp()
        _, _, player = case.player("Ana")
        return {
            "igrac": player.get("/igrac/igra").get_data(as_text=True),
            "monitor": case.app.test_client().get("/monitor").get_data(as_text=True),
            "voditelj": case.host_http.get(f"/kreator/voditelj/{case.quiz_id}").get_data(as_text=True),
        }
    finally:
        case.doCleanups()
        case.doClassCleanups()


def main():
    chrome = sys.argv[1] if len(sys.argv) > 1 else "google-chrome"
    static = Path(__file__).resolve().parents[1] / "static"
    with TemporaryDirectory(prefix="domski-kviz-browser-") as directory:
        directory = Path(directory)
        pages = {role: inline_assets(page, static) for role, page in render_pages().items()}
        sizes = [
            ("igrac", 320, 568), ("igrac", 390, 844), ("igrac", 568, 320),
            ("monitor", 1366, 768), ("monitor", 1920, 1080), ("voditelj", 1366, 768),
        ]
        frames = "".join(
            f'<iframe data-role="{role}" width="{width}" height="{height}" '
            f'srcdoc="{html.escape(pages[role], quote=True)}"></iframe>'
            for role, width, height in sizes
        )
        probe = directory / "review.html"
        probe.write_text('<meta charset="utf-8"><pre id="results"></pre>' + frames + PROBES)
        completed = subprocess.run(
            [chrome, "--headless", "--disable-gpu", "--disable-dev-shm-usage",
             "--disable-background-networking", f"--user-data-dir={directory / 'profile'}",
             "--virtual-time-budget=3000", "--dump-dom", probe.as_uri()],
            capture_output=True, text=True, timeout=45, check=True,
        )
        match = re.search(r'<pre id="results">(.*?)</pre>', completed.stdout, re.DOTALL)
        if not match or not match[1]:
            raise RuntimeError("Chrome nije vratio rezultate provere")
        result = json.loads(html.unescape(match[1]))
        if isinstance(result, dict):
            raise RuntimeError(result["error"])
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
