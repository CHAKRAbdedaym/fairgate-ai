public with sharing class FairgateBridge {
    public static FairgateActionResult invoke(String operation, String campaignId) {
        FairgateActionResult result = new FairgateActionResult();
        result.success = false;
        try {
            if (!FeatureManagement.checkPermission('Fairgate_Agent_Actions')) {
                result.error = 'FAIRGATE action permission required.';
                return result;
            }
            Id recordId = Id.valueOf(campaignId);
            List<Campaign> authorized = [SELECT Id FROM Campaign WHERE Id = :recordId WITH USER_MODE LIMIT 1];
            if (authorized.isEmpty()) {
                result.error = 'Campaign is not accessible.';
                return result;
            }
            HttpRequest request = new HttpRequest();
            request.setEndpoint('callout:FairgateBridge/actions');
            request.setMethod('POST');
            request.setHeader('Content-Type', 'application/json');
            request.setTimeout(60000);
            request.setBody(JSON.serialize(new Map<String, Object>{
                'action' => operation, 'salesforce_campaign_id' => String.valueOf(recordId)
            }));
            HttpResponse response = new Http().send(request);
            if (response.getStatusCode() >= 200 && response.getStatusCode() < 300) {
                result.success = true;
                result.resultJson = response.getBody();
            } else {
                result.error = 'FAIRGATE action returned HTTP ' + response.getStatusCode() + '. No success is assumed.';
            }
        } catch (Exception e) {
            result.error = 'Action unavailable. Verify campaign access, Named Credential and bridge configuration.';
        }
        return result;
    }
}
