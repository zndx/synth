import { Typography } from "antd";
import FilesFlow from "../components/FilesFlow";

const { Title, Text } = Typography;

/** The SD card as a navigable atlas — KITS, SAMPLES, SONGS, SYNTHS in
 * the same flow grammar as the Deluge menu tree. */
function FilesPage() {
  return (
    <div style={{ padding: 16, display: "flex", flexDirection: "column", gap: 12 }}>
      <div style={{ display: "flex", alignItems: "baseline", gap: 12 }}>
        <Title level={5} style={{ margin: 0 }}>Files</Title>
        <Text type="secondary" style={{ fontSize: 12 }}>
          the card's resources, surfaced — sounds, samples, songs
        </Text>
      </div>
      <div className="w-full rounded-md border border-kumo-hairline bg-kumo-base p-2 overflow-x-auto">
        <FilesFlow />
      </div>
    </div>
  );
}

export default FilesPage;
