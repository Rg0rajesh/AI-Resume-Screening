import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def send_email(smtp_email, smtp_password, to_email, subject, body):
    """Send email via Gmail SMTP"""
    try:
        msg = MIMEMultipart('alternative')
        msg['From'] = smtp_email
        msg['To'] = to_email
        msg['Subject'] = subject
        
        html_body = f"""
        <html><body style="font-family: Poppins, Arial, sans-serif; background: #FDF6F0; padding: 30px;">
        <div style="max-width: 600px; margin: 0 auto; background: white; border-radius: 16px; 
                    padding: 40px; box-shadow: 0 4px 20px rgba(0,0,0,0.1);">
            <div style="background: linear-gradient(135deg, #E97451, #D4A373); 
                        padding: 20px; border-radius: 12px; text-align: center; margin-bottom: 30px;">
                <h1 style="color: white; margin: 0; font-size: 24px;">ResumeIQ</h1>
                <p style="color: rgba(255,255,255,0.9); margin: 5px 0 0;">AI-Powered Recruitment</p>
            </div>
            <div style="color: #333; line-height: 1.6; white-space: pre-line;">{body}</div>
            <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; 
                        text-align: center; color: #999; font-size: 12px;">
                Powered by ResumeIQ — AI Resume Screening Platform
            </div>
        </div>
        </body></html>
        """
        
        msg.attach(MIMEText(html_body, 'html'))
        
        with smtplib.SMTP('smtp.gmail.com', 587) as server:
            server.starttls()
            server.login(smtp_email, smtp_password)
            server.send_message(msg)
        
        return True, "Email sent successfully"
    except Exception as e:
        return False, str(e)

def send_shortlist_email(smtp_email, smtp_password, candidate_name, candidate_email, job_role, company_name, score):
    subject = f"🎉 Congratulations! You've been shortlisted for {job_role} at {company_name}"
    body = f"""Dear {candidate_name},

We are pleased to inform you that your application for the position of {job_role} at {company_name} has been reviewed and you have been SHORTLISTED!

Your ATS Score: {score:.1f}%

Our team was impressed with your profile and we would like to move forward with your application. 

Next Steps:
• You will receive interview details shortly
• Please keep your contact information updated
• Prepare for a technical discussion based on your skills

We look forward to speaking with you!

Best regards,
{company_name} Recruitment Team
Powered by ResumeIQ"""
    
    return send_email(smtp_email, smtp_password, candidate_email, subject, body)

def send_rejection_email(smtp_email, smtp_password, candidate_name, candidate_email, job_role, company_name, missing_skills):
    subject = f"Application Update — {job_role} at {company_name}"
    skills_str = ', '.join(missing_skills[:5]) if missing_skills else 'various required skills'
    body = f"""Dear {candidate_name},

Thank you for your interest in the {job_role} position at {company_name} and for taking the time to apply.

After careful review of your application, we regret to inform you that we will not be moving forward with your candidacy at this time.

Areas for Improvement:
• Skills to develop: {skills_str}
• Consider gaining more hands-on project experience
• Building a portfolio can strengthen future applications

We encourage you to continue developing your skills and apply for future opportunities. 

We appreciate your interest and wish you the best in your career journey.

Best regards,
{company_name} Recruitment Team
Powered by ResumeIQ"""
    
    return send_email(smtp_email, smtp_password, candidate_email, subject, body)
