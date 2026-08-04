import { Card } from "antd";

// Height arithmetic mirrors atelier's terminal slot: 100vh minus the
// 56px header, the 24px top/bottom content padding, and the footer band
// comes to ~200px of chrome, so the terminal well gets the rest (with a
// 400px floor so it stays usable on short viewports).
function TerminalPage() {
  return (
    <div style={{ height: "calc(100vh - 200px)", minHeight: 400 }}>
      <Card
        style={{ height: "100%" }}
        styles={{
          body: {
            padding: 0,
            background: "#0d1117",
            height: "100%",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          },
        }}
      >
        <span style={{ color: "#9fa5ac", fontSize: 13 }}>
          ghostty-web + ACP harness &mdash; grok &middot; vibe &middot; claude
          &mdash; coming
        </span>
      </Card>
    </div>
  );
}

export default TerminalPage;
