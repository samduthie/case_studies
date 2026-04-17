import PluginHeader from './PluginHeader'
import caseStudiesHtml from '../content/case-studies.html?raw'

export default function CaseStudiesIndex() {
  return (
    <div className="flex h-screen flex-col bg-stone-100">
      <PluginHeader title="Case Studies" />

      <iframe
        title="Case Studies"
        srcDoc={caseStudiesHtml}
        className="h-[calc(100vh-3.5rem)] w-full border-0"
        sandbox="allow-scripts allow-same-origin"
      />
    </div>
  )
}
