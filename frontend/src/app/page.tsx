import Link from 'next/link';

export default function HomePage() {
  return (
    <main className="min-h-screen bg-gradient-to-b from-blue-50 to-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        {/* Hero Section */}
        <section className="text-center mb-16">
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold text-gray-900 mb-6">
            ThemeMath
            <span className="text-blue-600">.</span>
          </h1>
          <p className="text-xl sm:text-2xl text-gray-600 max-w-3xl mx-auto mb-8">
            AI-powered themed mathematics puzzle & competition platform for universities
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link
              href="/admin/login"
              className="inline-flex items-center justify-center px-6 py-3 text-lg font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors"
            >
              Admin Dashboard
            </Link>
            <Link
              href="/submit"
              className="inline-flex items-center justify-center px-6 py-3 text-lg font-medium text-blue-600 bg-blue-50 rounded-lg hover:bg-blue-100 transition-colors"
            >
              Student Portal
            </Link>
          </div>
        </section>

        {/* Features */}
        <section className="grid md:grid-cols-3 gap-8 mb-16">
          <FeatureCard
            icon="🎨"
            title="Custom Themes"
            description="Create mathematics puzzles with any theme - from space exploration to cricket matches"
          />
          <FeatureCard
            icon="🤖"
            title="AI-Generated Questions"
            description="OpenRouter primary with Anthropic Claude fallback for mathematically validated questions"
          />
          <FeatureCard
            icon="📊"
            title="Analytics & Leaderboards"
            description="Track participation, performance, and generate detailed reports"
          />
        </section>

        {/* How it works */}
        <section className="mb-16">
          <h2 className="text-3xl font-bold text-center text-gray-900 mb-12">How It Works</h2>
          <div className="grid md:grid-cols-4 gap-8">
            <StepCard number={1} title="Create Campaign" description="Choose theme, categories, difficulty, and number of questions" />
            <StepCard number={2} title="Generate Questions" description="AI creates themed, mathematically validated questions" />
            <StepCard number={3} title="Design Posters" description="Generate beautiful PDF/PNG posters with QR codes" />
            <StepCard number={4} title="Collect Submissions" description="Students scan QR, verify email, and submit answers" />
          </div>
        </section>

        {/* CTA */}
        <section className="text-center bg-blue-600 text-white p-12 rounded-2xl">
          <h2 className="text-3xl font-bold mb-4">Ready to Create Your First Competition?</h2>
          <p className="text-blue-100 mb-8 max-w-2xl mx-auto">
            Join universities worldwide using ThemeMath to make mathematics engaging and fun.
          </p>
          <Link
            href="/admin/login"
            className="inline-flex items-center justify-center px-8 py-4 text-lg font-medium text-blue-600 bg-white rounded-lg hover:bg-gray-100 transition-colors"
          >
            Get Started Free
          </Link>
        </section>
      </div>

      <footer className="border-t py-8 mt-16">
        <div className="max-w-7xl mx-auto px-4 text-center text-gray-500">
          <p>ThemeMath v2.0.0 - Built for university mathematics education</p>
        </div>
      </footer>
    </main>
  );
}

function FeatureCard({ icon, title, description }: { icon: string; title: string; description: string }) {
  return (
    <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
      <div className="text-4xl mb-4">{icon}</div>
      <h3 className="text-xl font-semibold text-gray-900 mb-2">{title}</h3>
      <p className="text-gray-600">{description}</p>
    </div>
  );
}

function StepCard({ number, title, description }: { number: number; title: string; description: string }) {
  return (
    <div className="relative">
      <div className="absolute -top-4 left-1/2 -translate-x-1/2 w-12 h-12 rounded-full bg-blue-600 text-white flex items-center justify-center text-2xl font-bold">
        {number}
      </div>
      <div className="pt-10 text-center">
        <h3 className="text-lg font-semibold text-gray-900 mb-2">{title}</h3>
        <p className="text-gray-600 text-sm">{description}</p>
      </div>
    </div>
  );
}
