import Link from 'next/link';

export default function StudentPortal() {
  return (
    <div className="min-h-screen bg-parchment text-canvas font-text">
      <header className="border-b border-gold/20 bg-parchment sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-8 py-4">
          <div className="flex justify-between items-center">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 bg-gold rounded flex items-center justify-center">
                <span className="text-canvas font-bold text-sm">Q</span>
              </div>
              <span className="font-display font-bold text-xl text-canvas">Student Portal</span>
            </div>
            <div className="text-right">
              <div className="text-xs text-gold font-medium">Question 1 of 15</div>
              <div className="text-gold font-mono">14:32</div>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-md mx-auto py-8">
        <div className="bg-canvas rounded-xl p-6 shadow-2xl border border-gold/30">
          <div className="text-gold font-display text-xl mb-6">
            Question 1 — Algebra
          </div>
          <div className="text-chalk text-lg font-medium mb-8">
            Rama&rsquo;s chariot travels at 60 km/h. How far will it travel in 5 hours at the same speed?
          </div>
          <div className="space-y-4">
            <label className="flex items-center gap-3 p-3 bg-chalk/10 rounded-lg cursor-pointer hover:bg-chalk/20 transition-colors">
              <input type="radio" name="answer" className="accent-gold" />
              <span className="text-chalk">300 km</span>
            </label>
            <label className="flex items-center gap-3 p-3 bg-chalk/10 rounded-lg cursor-pointer hover:bg-chalk/20 transition-colors">
              <input type="radio" name="answer" className="accent-gold" />
              <span className="text-chalk">600 km</span>
            </label>
            <label className="flex items-center gap-3 p-3 bg-chalk/10 rounded-lg cursor-pointer hover:bg-chalk/20 transition-colors">
              <input type="radio" name="answer" className="accent-gold" />
              <span className="text-chalk">120 km</span>
            </label>
            <label className="flex items-center gap-3 p-3 bg-chalk/10 rounded-lg cursor-pointer hover:bg-chalk/20 transition-colors">
              <input type="radio" name="answer" className="accent-gold" />
              <span className="text-chalk">55 km</span>
            </label>
          </div>
        </div>

        <div className="mt-8 flex justify-between items-center">
          <button className="text-gold/70 hover:text-gold transition-colors">
            Hint
          </button>
          <button className="btn-primary">
            Submit Answer
          </button>
        </div>
      </div>
    </div>
  );
}
