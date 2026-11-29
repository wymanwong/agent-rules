import { parsePropertyId } from "@hotelops/domain";

const demoProperty = parsePropertyId("demo-property");

export function App() {
  return (
    <main
      style={{
        minHeight: "100vh",
        margin: 0,
        display: "grid",
        placeItems: "center",
        fontFamily: "'IBM Plex Sans', 'Segoe UI', sans-serif",
        background:
          "linear-gradient(160deg, #0f1c1a 0%, #1a3a36 42%, #245b4e 100%)",
        color: "#f2f7f5",
      }}
    >
      <div style={{ textAlign: "center" }}>
        <h1
          style={{
            fontFamily: "'IBM Plex Serif', Georgia, serif",
            fontSize: "clamp(2.5rem, 6vw, 4.5rem)",
            margin: 0,
            letterSpacing: "-0.02em",
          }}
        >
          HotelOps
        </h1>
        <p style={{ marginTop: "0.75rem", opacity: 0.78 }}>
          Foundation shell · property {demoProperty}
        </p>
      </div>
    </main>
  );
}
