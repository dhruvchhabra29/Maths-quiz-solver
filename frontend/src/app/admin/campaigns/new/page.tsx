"use client";

import { useState } from 'react';
import Link from 'next/link';

export default function CampaignWizard() {
  const [step, setStep] = useState(1);
  const [form, setForm] = useState<{
    title: string;
    theme: string;
    themeContext: string;
    categories: string[];
    difficulty: number;
    numQuestions: number;
    marksPerQuestion: number;
    questionTypes: string[];
    instructions: string;
  }>({
    title: '',
    theme: '',
    themeContext: '',
    categories: [],
    difficulty: 5,
    numQuestions: 15,
    marksPerQuestion: 5,
    questionTypes: ['numeric', 'multiple_choice'],
    instructions: '',
  });

  const themes = [
    { id: 'diwali', name: 'Diwali Festival', description: 'Festival of lights celebration' },
    { id: 'space', name: 'Space Mission', description: 'Interstellar exploration' },
    { id: 'cricket', name: 'Cricket Match', description: 'Sports statistics' },
    { id: 'detective', name: 'Detective Mystery', description: 'Crime solving puzzles' },
    { id: 'cartoon', name: 'Cartoon Universe', description: 'Animated characters' },
  ];

  const categories = [
    'Algebra', 'Geometry', 'Calculus', 'Probability', 'Statistics',
    'Number Theory', 'Trigonometry', 'Arithmetic',
  ];

  const questionTypes = [
    { id: 'numeric', label: 'Numeric' },
    { id: 'multiple_choice', label: 'Multiple Choice' },
    { id: 'fraction', label: 'Fraction' },
    { id: 'algebraic', label: 'Algebraic Expression' },
    { id: 'multi_step', label: 'Multi-Step' },
  ];

  const nextStep = () => setStep((s) => Math.min(s + 1, 5));
  const prevStep = () => setStep((s) => Math.max(s - 1, 1));

  const renderStep1 = () => (
    <div className="space-y-8">
      <h2 className="font-display text-2xl font-bold text-chalk">1. Spark — What&rsquo;s the story?</h2>
      <p className="text-chalk/70 max-w-md">
        Pick a theme that will wrap your math questions in an engaging narrative.
      </p>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {themes.map((t) => (
          <button
            key={t.id}
            onClick={() => setForm({ ...form, theme: t.id, themeContext: t.description })}
            className={`border-2 rounded-xl p-4 text-left transition-all ${
              form.theme === t.id
                ? 'border-gold bg-gold/10'
                : 'border-chalk/20 hover:border-chalk/40'
            }`}
          >
            <div className="text-gold font-medium">{t.name}</div>
            <div className="text-chalk/60 text-xs mt-1">{t.description}</div>
          </button>
        ))}
      </div>
    </div>
  );

  const renderStep2 = () => (
    <div className="space-y-8">
      <h2 className="font-display text-2xl font-bold text-chalk">2. Shape — Configure the contest</h2>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div className="space-y-4">
          <label className="block text-sm font-medium text-chalk">Campaign Title</label>
          <input
            className="input-field"
            placeholder="e.g., Diwali Calculus Challenge"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
          />
        </div>
        <div className="space-y-4">
          <label className="block text-sm font-medium text-chalk">Mathematics Categories</label>
          <div className="flex flex-wrap gap-2">
            {categories.map((cat) => (
              <button
                key={cat}
                onClick={() => {
                  const cats = form.categories.includes(cat)
                    ? form.categories.filter((c) => c !== cat)
                    : [...form.categories, cat];
                  setForm({ ...form, categories: cats });
                }}
                className={`px-3 py-1.5 rounded text-sm transition-colors ${
                  form.categories.includes(cat)
                    ? 'bg-gold text-canvas'
                    : 'bg-chalk/10 border border-chalk/30 text-chalk'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>
      </div>
      <div className="bg-parchment/20 border border-gold/20 rounded-xl p-6 mt-8">
        <label className="block text-sm font-medium text-chalk mb-2">Difficulty Level (1-10)</label>
        <input
          type="range"
          min="1"
          max="10"
          value={form.difficulty}
          onChange={(e) => setForm({ ...form, difficulty: parseInt(e.target.value) })}
          className="w-full h-2 bg-chalk/20 rounded-lg appearance-none cursor-pointer accent-gold"
        />
        <div className="flex justify-between text-xs text-chalk/70 mt-2">
          <span>1 — Extremely Easy</span>
          <span>5 — Multi-step Algebra</span>
          <span>10 — Expert Proofs</span>
        </div>
      </div>
    </div>
  );

  const renderStep3 = () => (
    <div className="space-y-8">
      <h2 className="font-display text-2xl font-bold text-chalk">3. Witness — AI Generation Preview</h2>
      <p className="text-chalk/70 max-w-md">
        Watch as AI writes themed questions and SymPy validates them in real time.
      </p>
      <div className="bg-parchment/20 border border-gold/20 rounded-xl p-6 min-h-[300px]">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
          <span className="text-green-700 font-medium">AI generating questions...</span>
        </div>
        <div className="text-chalk/60 text-sm italic">
          &#34;Rama&rsquo;s chariot travels at 60 km/h. How far will it travel in 5 hours?&#34;
        </div>
        <div className="mt-4 flex items-center gap-2">
          <span className="w-1 h-1 bg-green-500 rounded-full" />
          <span className="text-xs text-green-700 font-medium">✓ SymPy validated: 600 km</span>
        </div>
        <div className="mt-4 flex items-center gap-2">
          <span className="w-1 h-1 bg-green-500 rounded-full" />
          <span className="text-xs text-green-700 font-medium">✓ Difficulty confirmed: Level 4</span>
        </div>
      </div>
      <div className="flex justify-end">
        <button
          onClick={() => {
            // Simulate AI generation
            alert('Questions generated and validated! Proceed to review.');
          }}
          className="btn-primary"
        >
          Generate Questions
        </button>
      </div>
    </div>
  );

  const renderStep4 = () => (
    <div className="space-y-8">
      <h2 className="font-display text-2xl font-bold text-chalk">4. Refine — Review & Approve</h2>
      <p className="text-chalk/70 max-w-md">
        Review each question. Edit text, adjust marks, or regenerate specific ones.
      </p>
      <div className="bg-parchment/20 border border-gold/20 rounded-xl p-6">
        <div className="flex justify-between items-start mb-4">
          <div>
            <div className="text-chalk font-medium">Q1: Rama&rsquo;s chariot travels at 60 km/h.</div>
            <div className="text-chalk/60 text-xs">Answer: 300 km | Marks: 5 | Difficulty: 4/10</div>
          </div>
          <div className="flex gap-2">
            <button className="text-xs bg-chalk/10 text-chalk px-2 py-1 rounded hover:bg-chalk/20">
              Edit
            </button>
            <button className="text-xs bg-gold text-canvas px-2 py-1 rounded hover:bg-gold/90">
              Approve
            </button>
          </div>
        </div>
        <div className="flex justify-between items-start mb-4">
          <div>
            <div className="text-chalk font-medium">Q2: If x + 5 = 12, what is x?</div>
            <div className="text-chalk/60 text-xs">Answer: 7 | Marks: 5 | Difficulty: 2/10</div>
          </div>
          <div className="flex gap-2">
            <button className="text-xs bg-chalk/10 text-chalk px-2 py-1 rounded hover:bg-chalk/20">
              Edit
            </button>
            <button className="text-xs bg-gold text-canvas px-2 py-1 rounded hover:bg-gold/90">
              Approve
            </button>
          </div>
        </div>
      </div>
      <div className="flex justify-end gap-4">
        <button onClick={prevStep} className="btn-secondary">
          Back
        </button>
        <button onClick={nextStep} className="btn-primary">
          Launch Campaign
        </button>
      </div>
    </div>
  );

  const renderStep5 = () => (
    <div className="text-center py-20">
      <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-6">
        <span className="text-green-800 font-bold text-2xl">✓</span>
      </div>
      <h2 className="font-display text-3xl font-bold text-chalk mb-4">Campaign Published!</h2>
      <p className="text-chalk/70 max-w-md mx-auto mb-8">
        Your themed mathematics competition is now live. Students can scan the QR code to participate.
      </p>
      <div className="bg-gold rounded-xl p-8 text-canvas inline-block">
        <div className="text-2xl font-display font-bold mb-2">QR Code Ready</div>
        <p className="text-sm">Scan to participate in the competition</p>
      </div>
      <div className="mt-8 flex gap-4 justify-center">
        <Link href="/admin" className="btn-secondary">
          Back to Dashboard
        </Link>
        <Link href="/admin/posters" className="btn-primary">
          Design Poster
        </Link>
      </div>
    </div>
  );

  const steps = [renderStep1, renderStep2, renderStep3, renderStep4, renderStep5];

  const progress = ((step - 1) / 4) * 100;

  return (
    <div className="min-h-screen bg-canvas text-chalk font-text">
      <header className="border-b border-gold/20 bg-canvas/80 backdrop-blur sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-8 py-4">
          <Link href="/admin" className="text-chalk/70 hover:text-gold">
            ← Back to Dashboard
          </Link>
        </div>
      </header>

      <div className="max-w-4xl mx-auto px-8 py-8">
        {/* Progress indicator */}
        <div className="mb-8">
          <div className="w-full bg-chalk/20 h-2 rounded-full overflow-hidden">
            <div
              className="bg-gold h-full transition-all duration-500"
              style={{ width: `${progress}%` }}
            />
          </div>
          <div className="flex justify-between text-xs text-chalk/70 mt-2">
            <span>Step {step} of 5</span>
            <span>{progress}% Complete</span>
          </div>
        </div>

        {steps[step - 1]()}

        {step < 5 && (
          <div className="mt-8 flex justify-between">
            <button onClick={prevStep} disabled={step === 1} className="btn-secondary">
              ← Back
            </button>
            <button onClick={nextStep} className="btn-primary">
              Next →
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
