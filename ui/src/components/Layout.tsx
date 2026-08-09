import { Layout as AntLayout, Tooltip, Typography } from "antd";
import { MoonOutlined, SunOutlined } from "@ant-design/icons";
import type { CSSProperties, ReactNode } from "react";
import { Link, useLocation } from "react-router-dom";
import { toggleColorMode, useColorMode } from "../theme/colorMode";

const { Header, Content, Footer } = AntLayout;
const { Text } = Typography;

const NAV_ITEMS = [
  { path: "/agenda", label: "Agenda" },
  { path: "/deluge", label: "Deluge" },
  { path: "/observe", label: "Observe" },
  { path: "/files", label: "Files" },
  { path: "/terminal", label: "Terminal" },
  { path: "/lineup", label: "Lineup" },
];

// Header chrome stays on the DARK ramp in both modes (atelier precedent).
// These are the k-ramp dark chrome colors, fixed.
const CHROME = {
  surface: "#101418",
  edge: "#30363c",
  text: "#e5e8ec",
  dim: "#9fa5ac",
  fill: "#21272d",
};

interface LayoutProps {
  children: ReactNode;
  /** Lock to viewport height, hide footer — for full-bleed pages like Deluge. */
  fullHeight?: boolean;
}

function Layout({ children, fullHeight }: LayoutProps) {
  const { pathname } = useLocation();
  const mode = useColorMode();

  const chromeLink = (active: boolean): CSSProperties => ({
    color: active ? CHROME.text : CHROME.dim,
    padding: "4px 12px",
    borderRadius: 4,
    fontSize: 14,
    textDecoration: "none",
    background: active ? CHROME.fill : "transparent",
    transition: "all 0.2s",
  });

  return (
    <AntLayout
      style={fullHeight
        ? { height: "100vh", overflow: "hidden" }
        : { minHeight: "100vh" }
      }
    >
      <Header
        style={{
          height: 56,
          lineHeight: "normal",
          display: "flex",
          alignItems: "center",
          gap: 16,
          background: CHROME.surface,
          borderBottom: `1px solid ${CHROME.edge}`,
          padding: "0 clamp(12px, 2vw, 24px)",
        }}
      >
        <Link
          to="/"
          style={{
            display: "flex",
            alignItems: "baseline",
            gap: 10,
            textDecoration: "none",
          }}
        >
          <span
            style={{
              fontWeight: 600,
              fontSize: 18,
              letterSpacing: 0.5,
              color: CHROME.text,
            }}
          >
            synth
          </span>
          <span style={{ fontSize: 12, color: CHROME.dim }}>keiretsu</span>
        </Link>
        <nav style={{ display: "flex", gap: 4, marginLeft: 16 }}>
          {NAV_ITEMS.map(({ path, label }) => {
            const active = pathname === path || pathname.startsWith(path + "/");
            return (
              <Link key={path} to={path} style={chromeLink(active)}>
                {label}
              </Link>
            );
          })}
        </nav>
        <Tooltip
          title={mode === "dark" ? "Switch to light mode" : "Switch to dark mode"}
          placement="bottomRight"
        >
          <a
            aria-label="Toggle color mode"
            onClick={() => toggleColorMode(mode)}
            style={{
              marginLeft: "auto",
              color: CHROME.dim,
              padding: "6px 10px",
              borderRadius: 4,
              fontSize: 18,
              lineHeight: 1,
              display: "inline-flex",
              alignItems: "center",
              cursor: "pointer",
              transition: "all 0.2s",
            }}
          >
            {mode === "dark" ? <SunOutlined /> : <MoonOutlined />}
          </a>
        </Tooltip>
      </Header>
      <Content
        style={fullHeight
          ? { padding: "0 8px", display: "flex", flexDirection: "column", overflow: "hidden" }
          : { padding: "24px clamp(16px, 3vw, 48px)" }
        }
      >
        {children}
      </Content>
      {!fullHeight && (
        <Footer style={{ textAlign: "center", background: "transparent" }}>
          <Text type="secondary">
            Synth v0.1.0 &mdash; federated studio engine
          </Text>
        </Footer>
      )}
    </AntLayout>
  );
}

export default Layout;
