use rune::tok;
use rune::{AppSpec, Color, Cx, El, col, el, row, text};

struct State;

fn hex(s: &str) -> Color { rune::color::hex(s).unwrap_or(Color::BLACK) }

fn drop_shape(size: f32, body: Color, glow: Color) -> El {
    // blood-drop mascot: glowing halo, crimson drop body, obsidian visor, red eyes
    col().key("mascot").size(size, size * 1.25).center()
        .child(el().key("halo").absolute(size * 0.02, size * 0.20).size(size * 0.96, size * 0.96).radius(size * 0.48).fill(glow.alpha(0.10)).shadow(28.0, 42.0, hex("#e11d48").alpha(0.5)))
        .child(el().key("halo2").absolute(size * 0.12, size * 0.30).size(size * 0.76, size * 0.76).radius(size * 0.38).fill(glow.alpha(0.16)))
        .child(el().key("tip").absolute(size * 0.25, 0.0).size(size * 0.50, size * 0.50).radius(size * 0.10).fill(body).rotate(0.785398))
        .child(el().key("body").absolute(size * 0.05, size * 0.26).size(size * 0.90, size * 0.92).radius(size * 0.45).fill(body).shadow(0.0, 10.0, hex("#450a0a").alpha(0.6)))
        .child(el().key("sheen").absolute(size * 0.18, size * 0.34).size(size * 0.22, size * 0.62).radius(size * 0.11).fill(hex("#fb7185").alpha(0.35)))
        .child(el().key("visor").absolute(size * 0.17, size * 0.48).size(size * 0.66, size * 0.31).radius(size * 0.155).fill(hex("#120306")))
        .child(el().key("eyeL").absolute(size * 0.27, size * 0.565).size(size * 0.16, size * 0.075).radius(size * 0.04).fill(hex("#ff2442")).shadow(8.0, 14.0, hex("#ff2442").alpha(0.9)).rotate(-0.20944))
        .child(el().key("eyeR").absolute(size * 0.57, size * 0.565).size(size * 0.16, size * 0.075).radius(size * 0.04).fill(hex("#ff2442")).shadow(8.0, 14.0, hex("#ff2442").alpha(0.9)).rotate(0.20944))
        .child(el().key("tearL").absolute(size * 0.335, size * 0.62).size(size * 0.032, size * 0.20).radius(size * 0.016).fill(hex("#e11d48")).shadow(4.0, 10.0, hex("#e11d48").alpha(0.8)))
        .child(el().key("tearR").absolute(size * 0.633, size * 0.62).size(size * 0.028, size * 0.16).radius(size * 0.014).fill(hex("#e11d48")).shadow(4.0, 10.0, hex("#e11d48").alpha(0.8)))
        .child(el().key("fangL").absolute(size * 0.36, size * 0.80).size(size * 0.11, size * 0.15).radius(size * 0.03).fill(hex("#ffe4e6")))
        .child(el().key("fangR").absolute(size * 0.53, size * 0.80).size(size * 0.11, size * 0.17).radius(size * 0.03).fill(hex("#ffe4e6")))
        .child(el().key("sigil").absolute(size * 0.43, size * 0.62).size(size * 0.14, size * 0.20).radius(size * 0.07).fill(hex("#ff2442")).shadow(10.0, 18.0, hex("#ff2442").alpha(0.9)))
        .child(el().key("drip1").absolute(size * 0.18, size * 1.10).size(size * 0.055, size * 0.28).radius(size * 0.027).fill(hex("#b91c1c")))
        .child(el().key("drip2").absolute(size * 0.76, size * 1.06).size(size * 0.045, size * 0.34).radius(size * 0.022).fill(hex("#e11d48")))
        .child(el().key("drip3").absolute(size * 0.50, size * 1.16).size(size * 0.035, size * 0.20).radius(size * 0.017).fill(hex("#dc2626")))
}

fn view(_s: &State, _: &mut Cx<State>) -> El {
    let crimson = hex("#e11d48");
    let ember = hex("#ff5a3c");
    let bg = hex("#080203");
    let panel = hex("#14060a");

    let bar_fill = el().key("barfill").size(450.0, 8.0).radius(4.0).fill(crimson).shadow(8.0, 20.0, crimson.alpha(0.8));

    col().key("root").w_full().h_full().fill(bg)
        .child(el().key("glow1").absolute(90.0, 80.0).size(520.0, 520.0).radius(260.0).fill(hex("#4c0519").alpha(0.55)).shadow(60.0, 120.0, hex("#9f1239").alpha(0.55)))
        .child(el().key("glow2").absolute(620.0, 260.0).size(360.0, 360.0).radius(180.0).fill(hex("#3b0764").alpha(0.0)))
        .child(el().key("topline").absolute(60.0, 48.0).size(1080.0, 1.0).fill(crimson.alpha(0.6)))
        .child(drop_shape(280.0, hex("#be123c"), crimson).absolute(70.0, 140.0))
        .child(el().key("title").absolute(430.0, 170.0).size(90.0, 110.0).radius(18.0).fill(crimson.alpha(0.22)).shadow(20.0, 50.0, crimson.alpha(0.65)))
        .child(text("RADSIM").key("wordmark").font(tok::type_::TITLE).color(hex("#fff1f2")).absolute(448.0, 166.0).shadow(0.0, 0.0, ember.alpha(0.55)))
        .child(text("BLOOD").key("bloodmark").font(tok::type_::SECTION).color(crimson).absolute(452.0, 268.0))
        .child(text("sanguine coding agent  ·  bbb memory  ·  runpod gpu").key("sub").font(tok::type_::BODY).color(hex("#fda4af")).absolute(454.0, 334.0))
        .child(text("❯ loading blood...  memory recall → tools → learn → serve").key("status").font(tok::type_::LABEL).color(hex("#fecdd3")).absolute(456.0, 388.0))
        .child(el().key("bartrack").absolute(456.0, 432.0).size(480.0, 8.0).radius(4.0).fill(hex("#3f0d16"))).child(bar_fill.absolute(456.0, 432.0))
        .child(text("reasoning: on   skills: learning   memory: bbb   gpu: ready").key("chips").font(tok::type_::MONO_CAPTION).color(hex("#fb7185")).absolute(456.0, 456.0))
        .child(el().key("panel").absolute(60.0, 540.0).size(1080.0, 150.0).radius(20.0).fill(panel).border(1.0, crimson.alpha(0.45)).shadow(16.0, 40.0, Color::BLACK.alpha(0.55)))
        .child(text("radsim>  ").key("prompt").font(tok::type_::BODY).color(crimson).absolute(88.0, 568.0))
        .child(text("/skills  /reasoning off  /runpod deploy Qwen3-Coder  /cmd create triage").key("cmdline").font(tok::type_::BODY).color(hex("#fff1f2")).absolute(184.0, 568.0))
        .child(text("● blood brain barrier recalled 4 memories before tool calls").key("log1").font(tok::type_::LABEL).color(hex("#fda4af")).absolute(88.0, 612.0))
        .child(text("● learned procedure → next run 41% faster").key("log2").font(tok::type_::LABEL).color(hex("#fb7185")).absolute(88.0, 640.0))
        .child(el().key("dripA").absolute(60.0, 48.0).size(6.0, 58.0).radius(3.0).fill(crimson))
        .child(el().key("dripB").absolute(110.0, 48.0).size(4.0, 26.0).radius(2.0).fill(hex("#9f1239")))
        .child(el().key("dripC").absolute(1040.0, 48.0).size(5.0, 40.0).radius(2.5).fill(crimson))
}

fn main() {
    rune::run(AppSpec::<State> {
        ..AppSpec::new("RadSim Blood Loader", (1200.0, 740.0), || State, view)
    });
}
