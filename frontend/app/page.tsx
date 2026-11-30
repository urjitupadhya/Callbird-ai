import TopBanner from '@/components/landing/TopBanner';
import Navbar from '@/components/landing/Navbar';
import Hero from '@/components/landing/Hero';
import TrustSection from '@/components/landing/TrustSection';
import VoicePlaygroundSection from '@/components/landing/VoicePlaygroundSection';
import EditorialSection from '@/components/landing/EditorialSection';
import FeaturesSection from '@/components/landing/FeaturesSection';
import Footer from '@/components/landing/Footer';

/**
 * Callbird AI — Clean enterprise landing page.
 *
 * Inspired by Soroco's design language:
 *   • Dark navy hero with bold headline & dual CTAs
 *   • Warm ivory trust/evidence section with quadrant chart & star rating
 *   • Interactive Voice Playground (test 14 voices in Hindi/English directly)
 *   • Editorial "three things worth reading" cards
 *   • Dark navy feature pillars
 *   • Simple enterprise footer
 */
export default function Home() {
  return (
    <div className="min-h-screen bg-white">
      <TopBanner />
      <Navbar />
      <main>
        <Hero />
        <TrustSection />
        <VoicePlaygroundSection />
        <EditorialSection />
        <FeaturesSection />
      </main>
      <Footer />
    </div>
  );
}
