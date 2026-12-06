import { Link } from 'react-router-dom';
import { ArrowRight, PlayCircle, BookOpen, Zap } from 'lucide-react';

export function AnalyticsPage() {
  return (
    <div
      className="wl-scroll flex-1 overflow-y-auto bg-white"
      style={{
        backgroundImage:
          'linear-gradient(to right, rgba(226, 232, 240, 0.45) 1px, transparent 1px), linear-gradient(to bottom, rgba(226, 232, 240, 0.45) 1px, transparent 1px)',
        backgroundSize: '28px 28px',
      }}
    >
      <div className="mx-auto flex max-w-4xl flex-col items-center px-6 py-16 text-center">
        <div className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-slate-100/90 px-4 py-1.5 text-xs font-semibold text-slate-700 shadow-xs">
          <Zap className="h-3.5 w-3.5 text-amber-500 fill-amber-400" />
          <span>Powered by Alpha Edge™ Technology</span>
        </div>

        <h1 className="mt-8 text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl leading-[1.15]">
          Find{' '}
          <span className="bg-gradient-to-r from-sky-500 via-indigo-500 to-purple-500 bg-clip-text text-transparent">
            Sector Rotation, RS &amp;
          </span>
          <br />
          <span className="bg-gradient-to-r from-indigo-500 to-purple-500 bg-clip-text text-transparent">
            Stage 2
          </span>{' '}
          Winners Early
        </h1>

        <p className="mt-5 max-w-2xl text-base text-slate-500 leading-relaxed">
          Know exactly which sectors are strong and which stocks are breaking
          <br className="hidden sm:inline" /> out — before everyone else.
        </p>

        <div className="mt-8 flex flex-col items-center gap-3">
          <Link
            to="/breadth"
            className="inline-flex items-center gap-2 rounded-xl bg-[#2563eb] px-8 py-3.5 text-sm font-bold text-white shadow-md hover:bg-blue-700 transition-colors"
          >
            <span>Explore Analytics</span>
            <ArrowRight className="h-4 w-4" />
          </Link>

          <div className="flex flex-wrap items-center justify-center gap-3 pt-1">
            <Link
              to="/courses"
              className="inline-flex items-center gap-2 rounded-xl bg-[#e11d48] px-6 py-3 text-sm font-bold text-white shadow-sm hover:bg-rose-700 transition-colors"
            >
              <PlayCircle className="h-4 w-4" />
              <span>Explore Courses</span>
            </Link>
            <Link
              to="/journal"
              className="inline-flex items-center gap-2 rounded-xl bg-[#22c55e] px-6 py-3 text-sm font-bold text-white shadow-sm hover:bg-emerald-600 transition-colors"
            >
              <BookOpen className="h-4 w-4" />
              <span>Explore Journal</span>
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
