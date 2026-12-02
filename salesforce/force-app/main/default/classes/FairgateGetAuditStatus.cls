public with sharing class FairgateGetAuditStatus {
    public class Input {
        @InvocableVariable(required=true label='Salesforce Campaign ID') public String campaignId;
    }
    @InvocableMethod(label='Get Audit Status' description='Invoke the authorized FAIRGATE get_audit_status action and return actual persisted results. Never approves, applies changes, or sends messages.' callout=true)
    public static List<FairgateActionResult> execute(List<Input> inputs) {
        List<FairgateActionResult> results = new List<FairgateActionResult>();
        for (Input input : inputs) results.add(FairgateBridge.invoke('get_audit_status', input.campaignId));
        return results;
    }
}
