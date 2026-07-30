import ArchitectureFlow from "./components/ArchitectureFlow";
import ExperimentResults from "./components/ExperimentResults";
import FaultVerseSection from "./components/FaultVerseSection";
import Footer from "./components/Footer";
import HeroGrid from "./components/HeroGrid";
import LiveDashboard from "./components/LiveDashboard";
import Navbar from "./components/Navbar";
import PhysicalDemo from "./components/PhysicalDemo";
import TeamSection from "./components/TeamSection";
import TopoFaultSection from "./components/TopoFaultSection";

export default function App() {
  return (
    <>
      <Navbar />
      <main>
        <HeroGrid />
        <LiveDashboard />
        <FaultVerseSection />
        <TopoFaultSection />
        <ArchitectureFlow />
        <ExperimentResults />
        <PhysicalDemo />
        <TeamSection />
      </main>
      <Footer />
    </>
  );
}
