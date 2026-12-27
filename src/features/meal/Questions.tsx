import type { Question } from "../../../shared/estimate";

interface Props {
  questions: Question[];
  answers: number[];
  onAnswer: (position: number, option: number) => void;
}

export function Questions({ questions, answers, onAnswer }: Props) {
  return questions.map((question, position) => (
    <div key={question.question} role="group" aria-label={question.question} className="rounded-2xl bg-accent-soft p-4">
      <p className="mb-3 font-semibold">{question.question}</p>
      <div className="flex flex-wrap gap-2">
        {question.options.map((option, index) => (
          <button
            key={option.label}
            type="button"
            aria-pressed={(answers[position] ?? 0) === index}
            onClick={() => onAnswer(position, index)}
            className="min-h-11 rounded-full border border-control bg-surface px-4 font-medium transition-colors duration-150 aria-pressed:border-accent aria-pressed:bg-accent aria-pressed:text-on-accent"
          >
            {option.label}
          </button>
        ))}
      </div>
    </div>
  ));
}
