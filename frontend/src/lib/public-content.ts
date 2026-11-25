export const publicPages = {
  platform: {
    label: 'Platform', title: 'One view of warehouse operations.',
    intro: 'Follow the evidence from a physical observation to a reviewable operational decision.',
    sections: [
      { id: 'inventory', title: 'Inventory intelligence', body: 'Review products, stock movements, batches, and inventory conditions in the operational workspace. Managers can compare what the system records with what the floor team observes.' },
      { id: 'twin', title: 'Warehouse digital twin', body: 'Browse the warehouse layout and inspect relevant operational signals. Connected hardware and live readings depend on the environment configuration.' },
      { id: 'decisions', title: 'Decision support', body: 'Bring forecasts, risk signals, and relevant actions into a review. Recommendations should have an accountable human owner before they change operations.' },
      { id: 'reports', title: 'Operational reporting', body: 'Use inventory, demand, sales, and expiry reports to trace trends and investigate exceptions. Report availability depends on the records available in the workspace.' },
    ],
  },
  solutions: {
    label: 'Solutions', title: 'Make the next decision clearer.',
    intro: 'Keep inventory, planning, and floor teams looking at the same operational evidence.',
    sections: [
      { id: 'visibility', title: 'Inventory visibility', body: 'Trace where stock sits, what has moved, and which counts need attention.' },
      { id: 'demand', title: 'Demand planning', body: 'Use demand history and forecasts to compare available supply with likely needs. Check the quality and age of the inputs before using a forecast to replenish stock.' },
      { id: 'risk', title: 'Expiry and risk', body: 'Review batches nearing expiry, identify where demand is weak, and agree on an appropriate response before acting.' },
      { id: 'optimization', title: 'Stock optimization', body: 'Compare stock pressure across locations and investigate overstock or shortages. Use the warehouse map to connect an issue with a physical zone.' },
    ],
  },
  technology: {
    label: 'Technology', title: 'How the evidence comes together.',
    intro: 'NeuroStack connects a browser workspace to backend services for inventory, forecasting, vision, and operational decisions.',
    sections: [
      { id: 'vision', title: 'Computer vision', body: 'The vision pipeline uses YOLO models for product detection. Results can include confidence and capture evidence. Review uncertain detections before they affect inventory.' },
      { id: 'forecasting', title: 'Predictive analytics', body: 'Forecast services combine operational history and trained forecasting models. Model suitability depends on data coverage and evaluation over time.' },
      { id: 'architecture', title: 'Application architecture', body: 'Next.js provides the website and workspace. FastAPI serves the operational APIs and SQLAlchemy handles persistence. Native Three.js renders the authenticated warehouse twin.' },
      { id: 'access', title: 'Access controls', body: 'Operational access is assigned by role. The public website uses illustrative content and has a separate inquiry endpoint.' },
    ],
  },
  'ai-agents': {
    label: 'AI Agents', title: 'Specialized roles. Shared evidence.',
    intro: 'Each agent works with a different input and contributes an output that a warehouse team can review.',
    sections: [
      { id: 'vision', title: 'Computer Vision', body: 'Input: an authorized capture. Output: detected items with confidence and reviewable evidence. Depends on the configured detector and available camera input.' },
      { id: 'inventory', title: 'Inventory Intelligence', body: 'Input: products and stock transactions. Output: stock levels and threshold signals. Depends on accurate product identifiers and stock records.' },
      { id: 'demand', title: 'Demand Forecasting', body: 'Input: historical demand and product data. Output: forecast horizons and potential stock pressure. Depends on sufficient history and compatible model files.' },
      { id: 'expiry', title: 'Expiry Management', body: 'Input: inventory batches and expiry dates. Output: at-risk inventory and follow-up recommendations. Depends on complete batch records.' },
      { id: 'analytics', title: 'Business Intelligence', body: 'Input: operational and commercial records. Output: summaries and trends for investigation. Depends on records present in the workspace.' },
      { id: 'decision', title: 'Decision Support', body: 'Input: signals and proposals from operational services. Output: a recommendation or review item. Connecting a signal to an approval is a separate workflow.' },
      { id: 'assistant', title: 'NeuroStack AI', body: 'Input: a question and the operational context the system can retrieve. Output: an explanation or response. General conversational responses require a configured model provider.' },
    ],
  },
  research: {
    label: 'Research', title: 'Questions we are investigating.',
    intro: 'Current research themes from the project. Published results and model benchmarks will be added when validated.',
    sections: [
      { id: 'inventory-grounding', title: 'From camera to inventory record', body: 'How can a team reconcile a detection with a product record and capture disagreements without double counting?' },
      { id: 'forecast-variation', title: 'Operational forecasting', body: 'How does model performance change across products, demand patterns, and forecast horizons?' },
      { id: 'human-review', title: 'Human review and decisions', body: 'What evidence helps an operator make a better decision? How should the system record that evidence and the resulting outcome?' },
    ],
  },
  about: {
    label: 'About', title: 'Warehouse intelligence built around people.',
    intro: 'NeuroStack is a project for connecting the systems warehouses already rely on and giving operators a clearer view of what needs their attention.',
    sections: [
      { id: 'vision', title: 'Our focus', body: 'Bring together inventory, computer vision, forecasting, and risk information so the warehouse team can decide from the same evidence.' },
      { id: 'philosophy', title: 'Our approach', body: 'Keep outputs traceable, make uncertainty visible, and give people a clear role when decisions affect real operations.' },
    ],
  },
  contact: {
    label: 'Contact', title: 'Talk to NeuroStack.',
    intro: 'Tell us what you’re working on or what you’d like to know. We’ll use the email you provide to follow up.',
    sections: [],
  },
  'request-demo': {
    label: 'Request demo', title: 'Bring a real warehouse question.',
    intro: 'Share the workflow you’d like to explore. We’ll use your request to plan a focused walkthrough.',
    sections: [],
  },
  privacy: {
    label: 'Draft privacy policy', title: 'Privacy and data.',
    intro: 'Draft for review before production publication.',
    sections: [
      { id: 'requests', title: 'Public inquiries', body: 'The contact and demo forms collect the name, email, optional organization, and message you submit. The service stores the request and returns a reference. Use these forms for inquiry details and avoid including confidential warehouse records.' },
      { id: 'workspace', title: 'Workspace information', body: 'The private workspace processes records provided by authorized users and connected operational systems. Access depends on the user account and the deployed configuration.' },
      { id: 'questions', title: 'Questions and requests', body: 'Use the contact page to ask about information you submitted. Retention periods and controller details need owner review before launch.' },
    ],
  },
  terms: {
    label: 'Draft terms of use', title: 'Using NeuroStack.',
    intro: 'Draft for review before production publication.',
    sections: [
      { id: 'public-preview', title: 'Public previews', body: 'Examples on public pages illustrate the product and may describe workflow goals. Operational availability depends on the configuration and data in your private environment.' },
      { id: 'review', title: 'Operational decisions', body: 'A qualified person should verify predictions and recommendations before relying on them. Use the workspace only for operations you are authorized to access.' },
      { id: 'agreements', title: 'Deployment terms', body: 'Service commitments, contractual terms, and jurisdiction require owner approval before a production rollout.' },
    ],
  },
} as const;

export type PublicPage = keyof typeof publicPages;

export function isPublicPage(value: string): value is PublicPage {
  return Object.hasOwn(publicPages, value);
}
