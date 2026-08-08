import EvidenceStory from "./components/EvidenceStory";
import Footer from "./components/Footer";
import HeroGrid from "./components/HeroGrid";
import Navbar from "./components/Navbar";
import PhysicalDemo from "./components/PhysicalDemo";
import PlatformStory from "./components/PlatformStory";
import SystemLoop from "./components/SystemLoop";
import TeamSection from "./components/TeamSection";

export default function App() {
  return (
    <>
      <Navbar />
      <main>
        <HeroGrid />
        <PhysicalDemo />
        <PlatformStory />
        <SystemLoop />
        <EvidenceStory />
        <TeamSection />
      </main>
      <Footer />
    </>
  );
}
