const highRiskEmail = /\b(refund|charged?|cancell?ation|complaint|manager|outage|urgent|broken|account-specific|invoice)\b/i;

export function mustReview(email: string, knowledgeEscalated: boolean): boolean {
  return knowledgeEscalated || highRiskEmail.test(email);
}
