import Icon from "@/components/Icon";
import type { Question } from "@/lib/types";
import { card, cardTitle, field } from "@/lib/ui";

type Props = {
  number: number;
  question: Question;
  answer: string;
  onAnswer: (answer: string) => void;
  onPick: (answer: string) => void; // A suggestion was clicked
};

export default function QuestionCard({ number, question, answer, onAnswer, onPick }: Props) {
  return (
    <div
      id={`question-${number}`}
      style={{ animationDelay: `${number * 70}ms` }}
      className={`${card} animate-rise p-5 transition-colors duration-300 sm:p-6 ${
        answer.trim() ? "border-brand-line" : ""
      }`}
    >
      <h2 className={cardTitle}>
        {number}. {question.question}
      </h2>
      <p className="mt-1 text-sm text-muted">{question.why_it_matters}</p>

      <div className="my-4 flex flex-wrap gap-2">
        {question.suggested_answers.map((suggestion) => {
          const chosen = answer === suggestion;
          return (
            <button
              key={suggestion}
              onClick={() => onPick(suggestion)}
              aria-pressed={chosen}
              className={`flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-left text-sm transition duration-200 active:scale-95 ${
                chosen
                  ? "border-brand bg-brand font-semibold text-white"
                  : "border-line bg-raised hover:border-muted"
              }`}
            >
              {chosen && <Icon name="check" size={14} />}
              {suggestion}
            </button>
          );
        })}
      </div>

      <input
        aria-label={`Answer for: ${question.question}`}
        placeholder="Pick a suggestion or type your own answer"
        value={answer}
        onChange={(e) => onAnswer(e.target.value)}
        className={field}
      />
    </div>
  );
}
