import Link from 'next/link';

/**
 * "Three things worth reading" editorial section.
 * Mirrors Soroco's "Latest from Soroco" editorial layout with
 * large serif heading and 3 article cards.
 */
export default function EditorialSection() {
  const articles = [
    {
      tag: 'Architecture',
      title: 'Why policy should never live inside the prompt',
      description:
        'How Callbird separates the LLM\'s conversational ability from deterministic policy enforcement using compiled AST rules.',
      href: '/product',
      readTime: '5 min read',
    },
    {
      tag: 'Voice',
      title: '14 production voices, one unified API',
      description:
        'From Sarvam Hindi dialects to ElevenLabs multilingual — how we built a voice catalog that sounds local everywhere.',
      href: '/console',
      readTime: '4 min read',
    },
    {
      tag: 'Security',
      title: 'Zero-trust governance for autonomous callers',
      description:
        'Every action goes through a compiled policy engine. Every decision is logged to an immutable audit ledger.',
      href: '/security',
      readTime: '6 min read',
    },
  ];

  return (
    <section className="bg-[#faf8f5] py-20 sm:py-28 border-t border-gray-100">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Section header */}
        <div className="mb-12 sm:mb-16">
          <p className="text-xs text-gray-400 uppercase tracking-wider font-medium mb-3">
            Latest from Callbird
          </p>
          <h2 className="text-[#0c3547] text-3xl sm:text-4xl md:text-5xl font-bold leading-tight max-w-xl">
            Three things worth
            <br />
            reading before you
            <br />
            deploy a voice agent.
          </h2>
        </div>

        {/* Article cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {articles.map((article) => (
            <Link
              key={article.title}
              href={article.href}
              className="group bg-white rounded-2xl border border-gray-200 p-6 sm:p-8 shadow-sm hover:shadow-md transition-shadow"
            >
              {/* Tag */}
              <div className="flex items-center gap-2 mb-4">
                <span className="text-xs font-medium text-[#2b8a7e] bg-[#e6f7f5] px-2.5 py-1 rounded-full">
                  {article.tag}
                </span>
                <span className="text-xs text-gray-400">{article.readTime}</span>
              </div>

              {/* Title */}
              <h3 className="text-[#0c3547] text-lg font-bold leading-snug mb-3 group-hover:text-[#2b8a7e] transition-colors">
                {article.title}
              </h3>

              {/* Description */}
              <p className="text-gray-500 text-sm leading-relaxed">
                {article.description}
              </p>

              {/* Read more arrow */}
              <div className="mt-4 text-[#2b8a7e] text-sm font-medium flex items-center gap-1 group-hover:gap-2 transition-all">
                Read more
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                </svg>
              </div>
            </Link>
          ))}
        </div>
      </div>
    </section>
  );
}

