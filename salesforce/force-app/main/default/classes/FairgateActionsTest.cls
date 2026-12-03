@IsTest
private class FairgateActionsTest {
    private class BridgeMock implements HttpCalloutMock {
        public HttpResponse respond(HttpRequest request) {
            System.assertEquals('callout:FairgateBridge/actions', request.getEndpoint());
            System.assertEquals('POST', request.getMethod());
            System.assert(!request.getBody().contains('approve'));
            HttpResponse r = new HttpResponse(); r.setStatusCode(200);
            r.setBody('{"result":{"status":"completed","risk_score":100},"messages_sent":0}');
            return r;
        }
    }
    @IsTest static void restrictedWithoutPermission() {
        FairgateActionResult result = FairgateBridge.invoke('run_audit', 'invalid');
        System.assertEquals(false, result.success);
        System.assertNotEquals(null, result.error);
    }
    @IsTest static void invokesActualHttpBoundary() {
        Campaign c = new Campaign(Name='Synthetic Apex Test', IsActive=false); insert c;
        PermissionSet ps = [SELECT Id FROM PermissionSet WHERE Name='Fairgate_Operator' LIMIT 1];
        // Separate setup DML from non-setup DML with a test runAs boundary.
        System.runAs(new User(Id=UserInfo.getUserId())) {
            if ([SELECT count() FROM PermissionSetAssignment WHERE AssigneeId = :UserInfo.getUserId() AND PermissionSetId = :ps.Id] == 0) {
                insert new PermissionSetAssignment(AssigneeId=UserInfo.getUserId(), PermissionSetId=ps.Id);
            }
        }
        System.runAs(new User(Id=UserInfo.getUserId())) {
        Test.setMock(HttpCalloutMock.class,new BridgeMock());
        Test.startTest();
        FairgateGetCampaign.Input input=new FairgateGetCampaign.Input();input.campaignId=c.Id;
        List<FairgateActionResult> output=FairgateGetCampaign.execute(new List<FairgateGetCampaign.Input>{input});
        FairgateRunAudit.Input inputRunAudit=new FairgateRunAudit.Input();inputRunAudit.campaignId=c.Id;
        System.assertEquals(true,FairgateRunAudit.execute(new List<FairgateRunAudit.Input>{inputRunAudit})[0].success);
        FairgateGetAuditStatus.Input inputGetAuditStatus=new FairgateGetAuditStatus.Input();inputGetAuditStatus.campaignId=c.Id;
        System.assertEquals(true,FairgateGetAuditStatus.execute(new List<FairgateGetAuditStatus.Input>{inputGetAuditStatus})[0].success);
        FairgateExplainFindings.Input inputExplainFindings=new FairgateExplainFindings.Input();inputExplainFindings.campaignId=c.Id;
        System.assertEquals(true,FairgateExplainFindings.execute(new List<FairgateExplainFindings.Input>{inputExplainFindings})[0].success);
        FairgateGetRemediation.Input inputGetRemediation=new FairgateGetRemediation.Input();inputGetRemediation.campaignId=c.Id;
        System.assertEquals(true,FairgateGetRemediation.execute(new List<FairgateGetRemediation.Input>{inputGetRemediation})[0].success);
        FairgateCompareVersions.Input inputCompareVersions=new FairgateCompareVersions.Input();inputCompareVersions.campaignId=c.Id;
        System.assertEquals(true,FairgateCompareVersions.execute(new List<FairgateCompareVersions.Input>{inputCompareVersions})[0].success);
        FairgateCheckEligibility.Input inputCheckEligibility=new FairgateCheckEligibility.Input();inputCheckEligibility.campaignId=c.Id;
        System.assertEquals(true,FairgateCheckEligibility.execute(new List<FairgateCheckEligibility.Input>{inputCheckEligibility})[0].success);
        Test.stopTest();
        System.assertEquals(true,output[0].success);
        System.assert(output[0].resultJson.contains('messages_sent'));
        }
    }
}
