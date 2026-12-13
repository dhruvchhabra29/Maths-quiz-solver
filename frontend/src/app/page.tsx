import Link from 'next/link';

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-canvas text-chalk font-text">
      {/* Act 1: Recognition — Title page, type on ground */}
      <section
        className="scroll-snap-align-start h-screen flex flex-col justify-between px-8 py-12 border-b border-gold/20"
      >
        <div className="flex justify-between items-start">
          <div className="font-display text-2xl font-bold text-gold tracking-tight">
            Theme<span className="text-chalk">Math</span>
          </div>
          <nav className="flex gap-6 text-sm font-medium">
            <Link href="/admin/login" className="text-chalk/70 hover:text-gold transition-colors">
              Admin Dashboard
            </Link>
            <Link href="/submit" className="bg-gold text-canvas px-4 py-2 rounded hover:bg-gold/90 transition-colors">
              Student Portal
            </Link>
          </nav>
        </div>
        <div className="mt-20 max-w-3xl">
          <h1 className="font-display text-5xl md:text-7xl font-bold text-chalk leading-tight mb-6">
            University Mathematics,&nbsp;<br />
            Reimagined.
          </h1>
          <p className="text-lg text-chalk/70 max-w-md">
            Create themed mathematics competitions that students actually want to solve. AI writes the
            questions. SymPy validates every answer. Beautiful posters with QR codes in seconds.
          </p>
          <Link
            href="/admin/login"
            className="mt-8 inline-flex items-center justify-center px-8 py-4 bg-gold text-canvas font-display font-bold text-xl rounded-lg hover:bg-gold/90 transition-colors"
          >
            Create Your First Contest
          </Link>
        </div>
      </section>

      {/* Act 2: Tension — Pin + kinetic, copy assembles */}
      <section
        className="scroll-snap-align-start h-screen flex flex-col justify-center px-8 border-b border-gold/10"
      >
        <div className="max-w-2xl mx-auto">
          <h2 className="font-display text-3xl font-bold text-chalk mb-8">
            The problem with traditional math contests
          </h2>
          <div className="space-y-6">
            <div className="flex items-start gap-4">
              <span className="text-gold font-bold">Blank stares</span>
              <p className="text-chalk/70">Students disengage from photocopied worksheets with no feedback loop.</p>
            </div>
            <div className="flex items-start gap-4">
              <span className="text-gold font-bold">Zero engagement</span>
              <p className="text-chalk/70">No themes, no interactivity, no reason to care about the math.</p>
            </div>
            <div className="flex items-start gap-4">
              <span className="text-gold font-bold">Grading mountain</span>
              <p className="text-chalk/70">Teachers spend hours marking by hand instead of teaching.</p>
            </div>
          </div>
        </div>
      </section>

      {/* Act 3: Turn — PEAK, Reveal (iris) */}
      <section
        className="scroll-snap-align-start h-screen flex flex-col justify-center items-center px-8 border-b border-gold/10 relative overflow-hidden"
      >
        <div className="absolute inset-0 bg-gradient-to-b from-canvas/90 to-canvas z-10" />
        <div className="relative z-20 max-w-4xl">
          <h2 className="font-display text-3xl font-bold text-chalk mb-6 text-center">
            One QR code changes everything
          </h2>
          <div className="grid md:grid-cols-2 gap-8 items-center">
            <div className="bg-parchment/20 border border-gold/20 rounded-xl p-6">
              <div className="text-gold font-display text-xl mb-4">The Scan</div>
              <p className="text-chalk/70 text-sm mb-4">
                A student walks up, scans the poster with their phone camera.
              </p>
              <div className="flex items-center gap-3 text-chalk/70">
                <span className="text-gold">→</span> <span>No accounts</span>
              </div>
              <div className="flex items-center gap-3 text-chalk/70">
                <span className="text-gold">→</span> <span>No app installs</span>
              </div>
              <div className="flex items-center gap-3 text-chalk/70">
                <span className="text-gold">→</span> <span>Instant access</span>
              </div>
            </div>
            <div className="bg-parchment/20 border border-gold/20 rounded-xl p-6">
              <div className="text-gold font-display text-xl mb-4">The Play</div>
              <p className="text-chalk/70 text-sm mb-4">
                Themed questions appear. Math is validated step by step. Scores update live.
              </p>
              <div className="flex items-center gap-3 text-chalk/70">
                <span className="text-gold">→</span> <span>Space missions</span>
              </div>
              <div className="flex items-center gap-3 text-chalk/70">
                <span className="text-gold">→</span> <span>Cricket matches</span>
              </div>
              <div className="flex items-center gap-3 text-chalk/70">
                <span className="text-gold">→</span> <span>Diwali festivals</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Act 4: Substance — Pin + scrub */}
      <section className="scroll-snap-align-start h-screen flex flex-col px-8 border-b border-gold/10">
        <div className="flex-1 flex flex-col justify-center">
          <h2 className="font-display text-3xl font-bold text-chalk mb-8 text-center">
            Behind the Scenes
          </h2>
          <div className="grid md:grid-cols-3 gap-8 max-w-6xl mx-auto">
            <div className="bg-parchment/20 p-6 rounded-lg border border-gold/20">
              <div className="text-gold font-display mb-2">AI Writes</div>
              <p className="text-chalk/70 text-sm">
                OpenRouter generates themed, mathematically accurate questions. Anthropic Claude stands by
                as fallback.
              </p>
            </div>
            <div className="bg-parchment/20 p-6 rounded-lg border border-gold/20">
              <div className="text-gold font-display mb-2">SymPy Validates</div>
              <p className="text-chalk/70 text-sm">
                Every answer is checked by SymPy — not trusted from AI. Step-by-step verification,
                guaranteed correct.
              </p>
            </div>
            <div className="bg-parchment/20 p-6 rounded-lg border border-gold/20">
              <div className="text-gold font-display mb-2">14 Puzzle Types</div>
              <p className="text-chalk/70 text-sm">
                Sudoku, KenKen, Kakuro, Logic Grid, Number Maze, and more — all playable in the browser.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Act 5: Range — Pan */}
      <section className="scroll-snap-align-start h-screen flex flex-col px-8 border-b border-gold/10">
        <div className="flex-1 flex flex-col justify-center">
          <h2 className="font-display text-3xl font-bold text-chalk mb-8 text-center">
            Any Theme. Any Story.
          </h2>
          <div className="flex gap-4 overflow-x-auto pb-8 max-w-6xl mx-auto snap-x snap-mandatory">
            {[
              { name: 'Space Mission', color: 'bg-blue-900/30 border-blue-500/30' },
              { name: 'Cricket Match', color: 'bg-green-900/30 border-green-500/30' },
              { name: 'Diwali Festival', color: 'bg-orange-900/30 border-orange-500/30' },
              { name: 'Detective Mystery', color: 'bg-purple-900/30 border-purple-500/30' },
              { name: 'Cartoon Universe', color: 'bg-pink-900/30 border-pink-500/30' },
            ].map((theme, i) => (
              <div
                key={i}
                className={`snap-start flex-shrink-0 w-48 h-32 rounded-xl border p-4 flex flex-col justify-center items-center gap-2 ${theme.color}`}
              >
                <span className="text-gold font-medium">{theme.name}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Act 6: Commitment — Pin + spotlight + magnet */}
      <section className="scroll-snap-align-start h-screen flex flex-col justify-center items-center px-8">
        <div className="bg-gold rounded-2xl p-12 text-canvas max-w-3xl text-center">
          <h2 className="font-display text-3xl font-bold mb-4">
            Ready to Create Your First Competition?
          </h2>
          <p className="text-canvas/90 mb-8">
            Join universities using ThemeMath to make mathematics engaging and fun.
          </p>
          <Link
            href="/admin/login"
            className="bg-canvas text-gold px-10 py-4 font-display font-bold text-xl rounded-lg hover:bg-navy transition-colors"
          >
            Get Started — It&rsquo;s Free
          </Link>
        </div>
      </section>
    </div>
  );
}
