interface NumberFieldProps {
  id: string;
  label: string;
  value: string;
  invalid: boolean;
  describedBy: string;
  onChange: (value: string) => void;
}

export function NumberField({
  id,
  label,
  value,
  invalid,
  describedBy,
  onChange,
}: NumberFieldProps) {
  return (
    <div className="grid gap-1">
      <label htmlFor={id} className="text-sm text-quiet">
        {label}
      </label>
      <input
        id={id}
        type="number"
        inputMode="decimal"
        min="0.01"
        max="1000"
        step="any"
        value={value}
        aria-invalid={invalid}
        aria-describedby={describedBy}
        onChange={(event) => onChange(event.target.value)}
        className="min-h-10 w-28 rounded-md border border-gray bg-page px-2.5 font-mono text-base font-medium aria-invalid:border-orange"
      />
    </div>
  );
}
