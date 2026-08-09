import { ConfigProvider, Spin } from "antd";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { Suspense, lazy } from "react";
import Layout from "./components/Layout";
import Landing from "./pages/Landing";
import { useColorMode } from "./theme/colorMode";
import { kumoAntdTheme } from "./theme/kumo";

const AgendaPage = lazy(() => import("./pages/AgendaPage"));
const DelugePage = lazy(() => import("./pages/DelugePage"));
const ObservePage = lazy(() => import("./pages/ObservePage"));
const FilesPage = lazy(() => import("./pages/FilesPage"));
const TerminalPage = lazy(() => import("./pages/TerminalPage"));
const LineupPage = lazy(() => import("./pages/LineupPage"));

const suspenseFallback = (
  <div
    style={{
      display: "flex",
      justifyContent: "center",
      alignItems: "center",
      height: "calc(100vh - 128px)",
    }}
  >
    <Spin size="large" />
  </div>
);

function App() {
  // Kumo/keiretsu bridge: AntD algorithm + tokens follow data-mode.
  const mode = useColorMode();
  return (
    <ConfigProvider theme={kumoAntdTheme(mode)}>
      <BrowserRouter>
        <Routes>
          <Route
            path="/"
            element={
              <Layout>
                <Landing />
              </Layout>
            }
          />
          <Route
            path="/agenda"
            element={
              <Layout>
                <Suspense fallback={suspenseFallback}>
                  <AgendaPage />
                </Suspense>
              </Layout>
            }
          />
          <Route
            path="/observe"
            element={
              <Layout>
                <Suspense fallback={suspenseFallback}>
                  <ObservePage />
                </Suspense>
              </Layout>
            }
          />
          <Route
            path="/files"
            element={
              <Layout>
                <Suspense fallback={suspenseFallback}>
                  <FilesPage />
                </Suspense>
              </Layout>
            }
          />
          <Route
            path="/deluge"
            element={
              <Layout fullHeight>
                <Suspense fallback={suspenseFallback}>
                  <DelugePage />
                </Suspense>
              </Layout>
            }
          />
          <Route
            path="/terminal"
            element={
              <Layout>
                <Suspense fallback={suspenseFallback}>
                  <TerminalPage />
                </Suspense>
              </Layout>
            }
          />
          <Route
            path="/lineup"
            element={
              <Layout fullHeight>
                <Suspense fallback={suspenseFallback}>
                  <LineupPage />
                </Suspense>
              </Layout>
            }
          />
        </Routes>
      </BrowserRouter>
    </ConfigProvider>
  );
}

export default App;
