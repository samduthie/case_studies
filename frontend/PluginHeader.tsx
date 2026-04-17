type PluginHeaderProps = {
  title: string
}

export default function PluginHeader({ title }: PluginHeaderProps) {
  return (
    <header className="flex h-14 items-center justify-between border-b border-stone-300 bg-stone-50 px-4">
      <div className="flex items-center gap-3">
        <h1 className="text-sm font-semibold tracking-wide text-stone-800">{title}</h1>
      </div>
    </header>
  )
}
